"""
Simple test to verify data generation and check feasibility manually
"""
import sys
sys.path.insert(0, 'c:\\Users\\gagan\\OneDrive\\Desktop\\EROH')
from data.data_generator import DataGenerator
from data.config import *
import numpy as np

gen = DataGenerator()
data = gen.generate()

print("=== GENERATION vs DEMAND CHECK ===\n")

for t in range(24):
    total_gen_mean = sum([data['generation'][r]['mean'][t] for r in REGIONS])
    total_gen_p90 = sum([data['generation'][r]['p90'][t] for r in REGIONS])
    total_demand = sum([data['demand'][r][t] for r in REGIONS])
    
    surplus_mean = total_gen_mean - total_demand
    surplus_p90 = total_gen_p90 - total_demand
    
    if t in [0, 6, 12, 18, 23]:  # sample hours
        print(f"Hour {t:2d}:")
        print(f"  Gen (mean): {total_gen_mean:6.0f} MW")
        print(f"  Gen (P90):  {total_gen_p90:6.0f} MW")
        print(f"  Demand:     {total_demand:6.0f} MW")
        print(f"  Surplus (mean): {surplus_mean:6.0f} MW ({surplus_mean/total_demand*100:+.1f}%)")
        print(f"  Surplus (P90):  {surplus_p90:6.0f} MW ({surplus_p90/total_demand*100:+.1f}%)")
        print()

print("\n=== 24-HOUR TOTALS ===")
total_gen_24h = sum([sum(data['generation'][r]['mean']) for r in REGIONS])
total_demand_24h = sum([sum(data['demand'][r]) for r in REGIONS])
print(f"Total generation (mean): {total_gen_24h:.0f} MWh")
print(f"Total demand:            {total_demand_24h:.0f} MWh")
print(f"System surplus:          {total_gen_24h - total_demand_24h:.0f} MWh ({(total_gen_24h/total_demand_24h-1)*100:.1f}%)")

print("\n=== STORAGE CAPACITY ===")
total_storage = sum([STORAGE_CONFIG[r]['capacity_mwh'] for r in REGIONS])
print(f"Total storage: {total_storage} MWh")
print(f"Can buffer:    {total_storage/total_demand_24h*24:.1f} hours of average demand")
