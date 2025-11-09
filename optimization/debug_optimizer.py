"""
Debug optimizer - print detailed solution to identify bottleneck
"""
import sys
sys.path.insert(0, 'c:\\Users\\gagan\\OneDrive\\Desktop\\EROH')
from data.data_generator import DataGenerator
from optimization.solver_config import get_solver
from optimization.core_optimizer import CoreOptimizer
import pulp

gen = DataGenerator()
data = gen.generate()
solver = get_solver()
opt = CoreOptimizer(data)
status = opt.solve(solver)

print(f"Status: {status}\n")

# Check a few critical hours
for t in [6, 12, 18]:  # morning peak, noon, evening peak
    print(f"\n=== HOUR {t} ===")
    total_gen = sum([data['generation'][r]['mean'][t] for r in opt.regions])
    total_demand = sum([data['demand'][r][t] for r in opt.regions])
    print(f"Available generation (mean): {total_gen:.0f} MW")
    print(f"Total demand: {total_demand:.0f} MW")
    
    total_dispatch = sum([pulp.value(opt.E_dispatch[r][t]) or 0 for r in opt.regions])
    total_served = sum([pulp.value(opt.D_served[r][t]) or 0 for r in opt.regions])
    total_unserved = sum([pulp.value(opt.U_unserved[r][t]) or 0 for r in opt.regions])
    total_curtail = sum([pulp.value(opt.C_curtail[r][t]) or 0 for r in opt.regions])
    
    print(f"Total dispatch: {total_dispatch:.0f} MW")
    print(f"Total served: {total_served:.0f} MW")
    print(f"Total unserved: {total_unserved:.0f} MW")
    print(f"Total curtailment: {total_curtail:.0f} MW")
    
    # Check one region in detail
    r = 'North'
    print(f"\nRegion {r}:")
    print(f"  Gen available: {data['generation'][r]['mean'][t]:.0f} MW")
    print(f"  Dispatch: {pulp.value(opt.E_dispatch[r][t]) or 0:.0f} MW")
    print(f"  Demand: {data['demand'][r][t]:.0f} MW")
    print(f"  Served: {pulp.value(opt.D_served[r][t]) or 0:.0f} MW")
    print(f"  Unserved: {pulp.value(opt.U_unserved[r][t]) or 0:.0f} MW")
    print(f"  Charge: {pulp.value(opt.E_charge[r][t]) or 0:.0f} MW")
    print(f"  Discharge: {pulp.value(opt.E_discharge[r][t]) or 0:.0f} MW")
    print(f"  SoC: {pulp.value(opt.SoC[r][t]) or 0:.0f} MWh")
