"""
Core MILP optimizer using PuLP implementing the tightened formulation (P90, reserve, VOLL, storage, transmission)
"""
import pulp
import numpy as np
from data.config import *

class CoreOptimizer:
    def __init__(self, data):
        self.data = data
        self.regions = list(data['generation'].keys())
        self.T = len(data['price'])
        self.trans_edges = list(TRANSMISSION_CAPACITY.keys())
        self.prob = pulp.LpProblem('RE_Optimization', pulp.LpMaximize)
        self.vars = {}

    def build_variables(self):
        R = self.regions
        T = self.T
        # continuous variables
        self.E_dispatch = pulp.LpVariable.dicts('E_dispatch', (R, range(T)), lowBound=0)
        self.E_charge = pulp.LpVariable.dicts('E_charge', (R, range(T)), lowBound=0)
        self.E_discharge = pulp.LpVariable.dicts('E_discharge', (R, range(T)), lowBound=0)
        self.SoC = pulp.LpVariable.dicts('SoC', (R, range(T+1)), lowBound=0)
        self.D_served = pulp.LpVariable.dicts('D_served', (R, range(T)), lowBound=0)
        self.U_unserved = pulp.LpVariable.dicts('U_unserved', (R, range(T)), lowBound=0)
        self.C_curtail = pulp.LpVariable.dicts('C_curtail', (R, range(T)), lowBound=0)
        # transmission sent along defined edges
        self.E_sent = pulp.LpVariable.dicts('E_sent', ([(e[0],e[1]) for e in self.trans_edges], range(T)), lowBound=0)
        # received is computed via loss factor during constraints
        # binary z for mutually exclusive charge/discharge
        self.z = pulp.LpVariable.dicts('z', (R, range(T)), lowBound=0, upBound=1, cat='Binary')

    def build_objective(self):
        # revenue (price-taking) minus costs
        revenue = []
        cost_storage = []
        cost_wheeling = []
        cost_curt = []
        cost_voll = []
        for r in self.regions:
            for t in range(self.T):
                price = self.data['price'][t]
                revenue.append(price * self.E_dispatch[r][t])
                cost_storage.append(COST_STORAGE * (self.E_charge[r][t] + self.E_discharge[r][t]))
                cost_curt.append(COST_CURTAILMENT * self.C_curtail[r][t])
                cost_voll.append(COST_VOLL * self.U_unserved[r][t])
        # wheeling cost applied once per edge per time (not per region loop!)
        for e in self.trans_edges:
            for t in range(self.T):
                cost_wheeling.append(COST_WHEELING * self.E_sent[(e[0],e[1])][t])
        
        self.prob += (pulp.lpSum(revenue) - pulp.lpSum(cost_storage) - pulp.lpSum(cost_wheeling)
                      - pulp.lpSum(cost_curt) - pulp.lpSum(cost_voll)), 'Net_Revenue'

    def build_constraints(self):
        R = self.regions
        T = self.T
        # 1) regional energy balance
        # LHS (sources): local generation dispatch + storage discharge + imports
        # RHS (uses): demand served + storage charge + exports
        for r in R:
            for t in range(T):
                imports = []
                exports = []
                for e in self.trans_edges:
                    if e[1] == r:  # incoming to r
                        loss = TRANSMISSION_LOSS.get((e[0],e[1]), 0.05)
                        imports.append((1-loss) * self.E_sent[(e[0],e[1])][t])
                    if e[0] == r:  # outgoing from r
                        exports.append(self.E_sent[(e[0],e[1])][t])
                # Balance: dispatch (from local gen) + discharge (from storage) + imports = served + charge + exports
                self.prob += (self.E_dispatch[r][t] + self.E_discharge[r][t] + pulp.lpSum(imports)
                              == self.D_served[r][t] + self.E_charge[r][t] + pulp.lpSum(exports)), f'Balance_{r}_{t}'
        # 2) demand fulfillment with slack
        for r in R:
            for t in range(T):
                self.prob += (self.D_served[r][t] + self.U_unserved[r][t] == self.data['demand'][r][t]), f'DemandFul_{r}_{t}'
        # 3) generation capacity with curtailment
        # Use mean for capacity (realistic available), P90 only for reserve calculation
        for r in R:
            for t in range(T):
                if USE_MEAN_FOR_CAPACITY:
                    G_available = float(self.data['generation'][r]['mean'][t])
                else:
                    G_available = float(self.data['generation'][r]['p90'][t])
                # dispatch + charge + exports + curtail <= G_available
                exports = [self.E_sent[(e[0],e[1])][t] for e in self.trans_edges if e[0]==r]
                self.prob += (self.E_dispatch[r][t] + self.E_charge[r][t] + pulp.lpSum(exports) + self.C_curtail[r][t] <= G_available), f'GenCap_{r}_{t}'
        # 4) storage dynamics and bounds
        for r in R:
            soc_max = STORAGE_CONFIG[r]['capacity_mwh']
            p_c_max = STORAGE_CONFIG[r]['power_mw']
            p_d_max = STORAGE_CONFIG[r]['power_mw']
            eff_c = STORAGE_CONFIG[r]['eff_charge']
            eff_d = STORAGE_CONFIG[r]['eff_discharge']
            # initial SoC
            self.prob += (self.SoC[r][0] == INITIAL_SOC_FRACTION * soc_max), f'SoC_init_{r}'
            for t in range(T):
                # SoC evolution: SoC_{t+1} = SoC_t + eta_c*E_charge - (1/eta_d)*E_discharge
                self.prob += (self.SoC[r][t+1] == self.SoC[r][t] + eff_c * self.E_charge[r][t] - (1.0/eff_d) * self.E_discharge[r][t]), f'SoC_evol_{r}_{t}'
                # bounds
                self.prob += (self.SoC[r][t] >= 0), f'SoC_low_{r}_{t}'
                self.prob += (self.SoC[r][t] <= soc_max), f'SoC_high_{r}_{t}'
                # Use big-M formulation for mutex (optional - can remove binary for LP speed)
                M = p_c_max  # use actual power as M
                self.prob += (self.E_charge[r][t] <= M * self.z[r][t]), f'Charge_mutex_{r}_{t}'
                self.prob += (self.E_discharge[r][t] <= p_d_max * (1 - self.z[r][t])), f'Discharge_mutex_{r}_{t}'
            # terminal SoC (daily neutrality)
            self.prob += (self.SoC[r][T] >= TERMINAL_SOC_MIN_FRACTION * soc_max), f'SoC_terminal_{r}'
        # 5) transmission capacity
        for e in self.trans_edges:
            fmax = TRANSMISSION_CAPACITY[e]
            for t in range(T):
                self.prob += (self.E_sent[(e[0],e[1])][t] <= fmax), f'TransCap_{e[0]}_{e[1]}_{t}'
        # 6) reserve requirement - ADAPTIVE based on supply-demand balance
        # Relax reserve during tight hours, enforce during surplus hours
        for t in range(T):
            total_gen_mean = sum([float(self.data['generation'][r]['mean'][t]) for r in R])
            total_demand_t = sum([self.data['demand'][r][t] for r in R])
            
            if total_gen_mean > 100:  # only enforce when meaningful generation available
                total_dispatch = pulp.lpSum([self.E_dispatch[r][t] for r in R])
                
                # Adaptive reserve: tighter during surplus, relaxed during deficit
                if total_gen_mean >= total_demand_t * 1.15:  # surplus hour (15%+ extra)
                    reserve_frac = RESERVE_REQUIREMENT  # full 2% reserve
                elif total_gen_mean >= total_demand_t * 1.05:  # moderate hour
                    reserve_frac = RESERVE_REQUIREMENT * 0.5  # 1% reserve
                else:  # tight hour (deficit risk)
                    reserve_frac = 0.01  # minimal 1% reserve for stability
                
                self.prob += (total_dispatch <= (1 - reserve_frac) * total_gen_mean), f'Reserve_{t}'
        # 7) reliability constraints - HARD TARGET
        # Overall reliability >= 97%
        total_forecast = sum([sum(self.data['demand'][r]) for r in R])
        self.prob += (pulp.lpSum([self.D_served[r][t] for r in R for t in range(T)]) >= 0.97 * total_forecast), 'Reliability_97_target'
        
        # Per-hour reliability floor >= 90% (prevent any single hour from dropping too low)
        for t in range(T):
            hourly_demand = sum([self.data['demand'][r][t] for r in R])
            hourly_served = pulp.lpSum([self.D_served[r][t] for r in R])
            if hourly_demand > 10:  # only enforce when meaningful demand
                self.prob += (hourly_served >= 0.90 * hourly_demand), f'Hourly_reliability_{t}'
        # 8) Evening SoC readiness constraint
        # Ensure batteries are charged for evening peak (hours 17-21)
        EVENING_HOUR = 17
        for r in R:
            soc_max = STORAGE_CONFIG[r]['capacity_mwh']
            # By hour 17, storage should be at least 75% charged for evening peak
            self.prob += (self.SoC[r][EVENING_HOUR] >= 0.75 * soc_max), f'Evening_SoC_ready_{r}'

    def solve(self, solver):
        self.build_variables()
        self.build_objective()
        self.build_constraints()
        result = self.prob.solve(solver)
        status = pulp.LpStatus[self.prob.status]
        return status

    def extract_results(self):
        # extract key variables and compute KPIs
        R = self.regions
        T = self.T
        res = {'E_dispatch':{}, 'E_charge':{}, 'E_discharge':{}, 'SoC':{}, 'D_served':{}, 'U_unserved':{}, 'C_curtail':{}}
        for r in R:
            res['E_dispatch'][r] = np.array([pulp.value(self.E_dispatch[r][t]) or 0.0 for t in range(T)])
            res['E_charge'][r] = np.array([pulp.value(self.E_charge[r][t]) or 0.0 for t in range(T)])
            res['E_discharge'][r] = np.array([pulp.value(self.E_discharge[r][t]) or 0.0 for t in range(T)])
            res['SoC'][r] = np.array([pulp.value(self.SoC[r][t]) or 0.0 for t in range(T+1)])
            res['D_served'][r] = np.array([pulp.value(self.D_served[r][t]) or 0.0 for t in range(T)])
            res['U_unserved'][r] = np.array([pulp.value(self.U_unserved[r][t]) or 0.0 for t in range(T)])
            res['C_curtail'][r] = np.array([pulp.value(self.C_curtail[r][t]) or 0.0 for t in range(T)])
        # compute KPIs
        total_demand = sum([sum(self.data['demand'][r]) for r in R])
        total_served = sum([res['D_served'][r].sum() for r in R])
        reliability = total_served / total_demand
        # transmission losses: sum loss*sent
        tx_losses = 0.0
        for e in self.trans_edges:
            for t in range(T):
                sent = pulp.value(self.E_sent[(e[0],e[1])][t]) or 0.0
                loss = TRANSMISSION_LOSS.get((e[0],e[1]), 0.05)
                tx_losses += loss * sent
        # storage losses via round-trip inefficiencies
        stor_losses = 0.0
        for r in R:
            eff_c = STORAGE_CONFIG[r]['eff_charge']
            eff_d = STORAGE_CONFIG[r]['eff_discharge']
            # Loss on charge: (1-eff_c) * charge
            stor_losses += sum((1-eff_c) * res['E_charge'][r])
            # Loss on discharge: discharge * (1/eff_d - 1)
            stor_losses += sum(res['E_discharge'][r] * (1.0/eff_d - 1))
        
        # Calculate loss as fraction of total energy throughput (dispatch + storage + transmission)
        total_energy_flow = sum([res['E_dispatch'][r].sum() for r in R]) + tx_losses + stor_losses
        loss_frac = (tx_losses + stor_losses) / (total_energy_flow + 1e-9)
        # revenue and costs
        revenue = 0.0
        costs = 0.0
        for r in R:
            for t in range(T):
                revenue += self.data['price'][t] * res['E_dispatch'][r][t]
                costs += COST_STORAGE * (res['E_charge'][r][t] + res['E_discharge'][r][t])
                costs += COST_CURTAILMENT * res['C_curtail'][r][t]
                costs += COST_VOLL * res['U_unserved'][r][t]
        # wheeling costs (once per edge, not per region)
        for e in self.trans_edges:
            for t in range(T):
                costs += COST_WHEELING * (pulp.value(self.E_sent[(e[0],e[1])][t]) or 0.0)
        ebitda = revenue - costs
        ebitda_margin = ebitda / (revenue + 1e-9)
        return {'status': pulp.LpStatus[self.prob.status], 'res': res, 'reliability': reliability, 'loss_frac': loss_frac, 'revenue': revenue, 'costs': costs, 'ebitda': ebitda, 'ebitda_margin': ebitda_margin}
