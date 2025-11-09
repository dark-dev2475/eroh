"""
Entry point: generate synthetic data, run optimizer and print KPIs
"""
from data.data_generator import DataGenerator
from optimization.solver_config import get_solver
from optimization.core_optimizer import CoreOptimizer


def main():
    generator = DataGenerator()
    data = generator.generate()
    solver = get_solver()
    opt = CoreOptimizer(data)
    status = opt.solve(solver)
    print('Solver status:', status)
    out = opt.extract_results()
    
    # Calculate min hourly reliability
    min_hourly_rel = 100.0
    for t in range(24):
        hourly_demand = sum([data['demand'][r][t] for r in opt.regions])
        hourly_served = out['res']['D_served'][opt.regions[0]][t]
        for r in opt.regions[1:]:
            hourly_served += out['res']['D_served'][r][t]
        if hourly_demand > 0:
            hourly_rel = hourly_served / hourly_demand
            min_hourly_rel = min(min_hourly_rel, hourly_rel)
    
    print('\n=== KPI SUMMARY ===')
    print(f"Reliability (overall): {out['reliability']*100:.2f}%")
    print(f"Min hourly reliability: {min_hourly_rel*100:.2f}%")
    print(f"Loss fraction: {out['loss_frac']*100:.2f}%")
    print(f"Revenue: INR {out['revenue']:.0f}")
    print(f"Costs: INR {out['costs']:.0f}")
    print(f"EBITDA: INR {out['ebitda']:.0f} (margin {out['ebitda_margin']*100:.2f}%)")

if __name__ == '__main__':
    main()
