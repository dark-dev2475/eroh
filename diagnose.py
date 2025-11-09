"""
Diagnostic script to identify infeasibility causes
"""
import sys
sys.path.insert(0, 'c:\\Users\\gagan\\OneDrive\\Desktop\\EROH')
from data.data_generator import DataGenerator
from data.config import *

def diagnose():
    gen = DataGenerator()
    data = gen.generate()
    
    print("=== DATA DIAGNOSTICS ===")
    for r in REGIONS:
        print(f"\n{r}:")
        p90_total = sum(data['generation'][r]['p90'])
        demand_total = sum(data['demand'][r])
        print(f"  Total P90 generation (24h): {p90_total:.2f} MWh")
        print(f"  Total demand (24h): {demand_total:.2f} MWh")
        print(f"  Storage capacity: {STORAGE_CONFIG[r]['capacity_mwh']} MWh")
        print(f"  Deficit: {max(0, demand_total - p90_total):.2f} MWh")
    
    print("\n=== SYSTEM LEVEL ===")
    total_p90 = sum([sum(data['generation'][r]['p90']) for r in REGIONS])
    total_demand = sum([sum(data['demand'][r]) for r in REGIONS])
    print(f"System P90 generation: {total_p90:.2f} MWh")
    print(f"System demand: {total_demand:.2f} MWh")
    print(f"System surplus: {total_p90 - total_demand:.2f} MWh ({(total_p90/total_demand - 1)*100:.1f}%)")
    print(f"Reserve requirement (5%): {0.05 * total_p90:.2f} MWh must stay uncommitted")
    print(f"Available after reserve: {0.95 * total_p90:.2f} MWh")
    print(f"Feasibility check: {'OK' if 0.95 * total_p90 >= total_demand else 'INSUFFICIENT'}")
    
    print("\n=== HOURLY CHECK (worst hours) ===")
    for t in range(24):
        p90_t = sum([data['generation'][r]['p90'][t] for r in REGIONS])
        demand_t = sum([data['demand'][r][t] for r in REGIONS])
        deficit = demand_t - 0.95*p90_t
        if deficit > 0:
            print(f"Hour {t}: P90={p90_t:.0f} MW, Demand={demand_t:.0f} MW, Deficit after reserve={deficit:.0f} MW")

if __name__ == '__main__':
    diagnose()
