"""
Minimal synthetic data generator for 24h horizon used by optimizer.
"""
import numpy as np
from data.config import *

np.random.seed(42)

class DataGenerator:
    def __init__(self, horizon=TIME_HORIZON):
        self.horizon = horizon
        self.hours = np.arange(horizon)

    def _solar_cf(self):
        # realistic diurnal solar shape (0 at night, peak ~0.85 at noon)
        # Hours 6-18 have solar (12 hours), peak at hour 12
        shape = np.maximum(0, np.sin(np.pi * (self.hours - 6) / 12))
        return 0.85 * shape  # peak CF 85% at noon

    def _wind_cf(self):
        # wind with stable 45% CF baseline (realistic for India)
        # minor hourly variation ±5% (night slightly higher, afternoon slightly lower)
        base = 0.45 * np.ones(self.horizon)
        # add small random hourly variation
        variation = np.random.uniform(-0.05, 0.05, self.horizon)
        return np.clip(base + variation, 0.38, 0.52)

    def generate(self):
        data = {'generation': {}, 'demand': {}, 'price': {}}
        # generate region-wise generation forecasts (mean and std) and P90
        for r, caps in CAPACITY_PER_REGION.items():
            solar_cap = caps['solar']
            wind_cap = caps['wind']
            solar_mean = solar_cap * self._solar_cf()
            wind_mean = wind_cap * self._wind_cf()
            solar_std = SOLAR_CV * solar_mean
            wind_std = WIND_CV * wind_mean
            total_mean = solar_mean + wind_mean
            total_std = np.sqrt(solar_std**2 + wind_std**2)
            # P90
            total_p90 = np.maximum(0, total_mean - P90_K * total_std)
            data['generation'][r] = {
                'mean': total_mean,
                'std': total_std,
                'p90': total_p90,
                'solar_mean': solar_mean,
                'wind_mean': wind_mean
            }
            # demand: system avg 9 GW (12 GW capacity * 0.75 avg CF = 9 GW generation)
            # Allow 10-15% surplus for storage/reserves
            # Per region: 9000 MW / 5 regions = 1800 MW avg → scale to ~1600-1800 MW base
            base = {'North':900,'South':1000,'East':850,'West':950,'Central':900}[r]
            load = np.ones(self.horizon)
            load[0:6] = 0.55     # night low: 55%
            load[6:10] = 1.10    # morning peak: 110% (reduced from 115%)
            load[10:17] = 0.85   # afternoon: 85%
            load[17:22] = 1.20   # evening peak: 120% (reduced from 125%)
            load[22:24] = 0.75   # late evening: 75%
            demand = base * load * np.random.uniform(0.98,1.02,self.horizon)
            data['demand'][r] = demand
        # prices
        prices = np.zeros(self.horizon)
        for t in self.hours:
            if 2 <= t < 6:
                prices[t] = np.random.uniform(*PRICE_RANGES['off_peak'])
            elif 7 <= t < 10:
                prices[t] = np.random.uniform(*PRICE_RANGES['morning_peak'])
            elif 11 <= t < 17:
                prices[t] = np.random.uniform(*PRICE_RANGES['afternoon'])
            elif 18 <= t < 22:
                prices[t] = np.random.uniform(*PRICE_RANGES['evening_peak'])
            else:
                prices[t] = np.random.uniform(3000,4500)
        data['price'] = prices
        return data

if __name__ == '__main__':
    gen = DataGenerator()
    d = gen.generate()
    print('Sample generation P90 (North):', d['generation']['North']['p90'][:5])
    print('Sample demand (North):', d['demand']['North'][:5])
    print('Prices:', d['price'][:5])
