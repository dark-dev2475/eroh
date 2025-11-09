"""
Identify which specific hours are causing unserved demand bottlenecks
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

print("="*70)
print("BOTTLENECK ANALYSIS - Hours with Unserved Demand")
print("="*70)

bottleneck_hours = []

for t in range(24):
    total_gen = sum([data['generation'][r]['mean'][t] for r in opt.regions])
    total_demand = sum([data['demand'][r][t] for r in opt.regions])
    total_served = sum([pulp.value(opt.D_served[r][t]) or 0 for r in opt.regions])
    total_unserved = sum([pulp.value(opt.U_unserved[r][t]) or 0 for r in opt.regions])
    total_storage_discharge = sum([pulp.value(opt.E_discharge[r][t]) or 0 for r in opt.regions])
    
    if total_unserved > 1:  # More than 1 MW unserved
        gap = total_demand - total_served
        gap_pct = gap / total_demand * 100
        
        bottleneck_hours.append({
            'hour': t,
            'demand': total_demand,
            'gen': total_gen,
            'served': total_served,
            'unserved': total_unserved,
            'storage_discharge': total_storage_discharge,
            'gap_pct': gap_pct
        })
        
        print(f"\nHour {t:2d}:")
        print(f"  Demand: {total_demand:6.0f} MW")
        print(f"  Generation: {total_gen:6.0f} MW")
        print(f"  Storage discharge: {total_storage_discharge:6.0f} MW")
        print(f"  Served: {total_served:6.0f} MW")
        print(f"  Unserved: {total_unserved:6.0f} MW ({gap_pct:.2f}%)")
        print(f"  Deficit: {total_demand - total_gen - total_storage_discharge:.0f} MW")

print("\n" + "="*70)
print(f"Total bottleneck hours: {len(bottleneck_hours)}")
print(f"Total unserved across all hours: {sum([h['unserved'] for h in bottleneck_hours]):.0f} MW")
print(f"Average gap in bottleneck hours: {sum([h['gap_pct'] for h in bottleneck_hours])/len(bottleneck_hours) if bottleneck_hours else 0:.2f}%")

# Check storage state at bottleneck hours
print("\n" + "="*70)
print("STORAGE STATE AT BOTTLENECK HOURS")
print("="*70)

for h in bottleneck_hours[:3]:  # Check first 3 bottlenecks
    t = h['hour']
    print(f"\nHour {t}:")
    for r in opt.regions:
        soc = pulp.value(opt.SoC[r][t]) or 0
        discharge = pulp.value(opt.E_discharge[r][t]) or 0
        max_discharge = data['storage'][r]['power_mw']
        utilization = discharge / max_discharge * 100 if max_discharge > 0 else 0
        print(f"  {r}: SoC={soc:.0f} MWh, Discharge={discharge:.0f} MW ({utilization:.0f}% of {max_discharge} MW max)")
