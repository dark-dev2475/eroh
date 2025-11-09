# AI/ML Framework for Renewable Energy Forecasting

## Overview
This document describes the conceptual AI/ML framework for demand forecasting, generation prediction, and price optimization. **Note:** This implementation uses synthetic forecasts to demonstrate the optimization model. In production, these would be replaced with trained ML models.

---

## 1. Demand Forecasting Module

### Objective
Predict hourly regional electricity demand 24-48 hours ahead with <5% MAPE.

### Proposed Approach: **LSTM (Long Short-Term Memory) Network**

**Input Features:**
- Historical demand (last 168 hours = 7 days)
- Time features: hour of day, day of week, month, is_holiday
- Weather: temperature, humidity (correlated with cooling/heating load)
- Calendar events: festivals, industrial schedules

**Architecture:**
```
Input Layer (168 timesteps × 5 features)
    ↓
LSTM Layer 1 (128 units, return_sequences=True)
    ↓
Dropout (0.2)
    ↓
LSTM Layer 2 (64 units)
    ↓
Dense Layer (32 units, ReLU)
    ↓
Output Layer (24 units) → 24-hour ahead forecast
```

**Training:**
- Loss: Mean Absolute Percentage Error (MAPE)
- Optimizer: Adam (lr=0.001)
- Data: 5 years hourly demand (43,800 samples)
- Validation split: 80/20
- Target MAPE: <5%

**Output:**
- `D_forecast[r, t]`: Predicted demand for region `r` at hour `t`
- Confidence intervals: ±10% (90% CI)

---

## 2. Generation Prediction Module

### Objective
Forecast renewable generation considering weather variability.

### 2.1 Solar Generation: **Gradient Boosting (LightGBM)**

**Input Features:**
- Solar irradiance forecast (GHI, DNI, DHI)
- Cloud cover probability
- Temperature, humidity
- Historical generation patterns
- Time features (hour, season)

**Model:**
```python
import lightgbm as lgb

model = lgb.LGBMRegressor(
    n_estimators=500,
    learning_rate=0.05,
    max_depth=8,
    num_leaves=31,
    objective='mae'
)
```

**Output:**
- Mean forecast: `μ_solar[r, t]`
- Std deviation: `σ_solar[r, t]` (from quantile regression)
- P90 forecast: `μ - 1.28*σ` (used in optimization for conservative bounds)

### 2.2 Wind Generation: **Physics-Informed Neural Network (PINN)**

**Why PINN?**
- Incorporates wind power curve physics
- Handles non-linear relationship between wind speed and power

**Input Features:**
- Wind speed forecast (m/s) at hub height
- Wind direction
- Air density (temperature, pressure)
- Turbulence intensity
- Historical generation

**Architecture:**
```
Input Layer (6 features)
    ↓
Physics Layer: Power Curve
    P = 0                     if v < 3 m/s
    P = (v³ - 3³)/(12³ - 3³)  if 3 ≤ v ≤ 12
    P = 1                     if 12 < v < 25
    P = 0                     if v ≥ 25
    ↓
Neural Network Correction Layer
    Dense(64, ReLU) → Dense(32, ReLU) → Output
```

**Output:**
- Mean forecast: `μ_wind[r, t]`
- Uncertainty: `σ_wind[r, t] = 0.25 * μ` (25% CV typical for wind)
- P90 forecast: `μ - 1.28*σ`

---

## 3. Price Optimization Module

### Objective
Determine optimal bidding strategy for IEX market to maximize revenue.

### Approach: **Reinforcement Learning (Deep Q-Network)**

**State Space:**
- Current hour
- Available generation
- Storage SoC
- Historical prices (last 24 hours)
- Competitor bid distribution (estimated)
- Reserve margin

**Action Space:**
- Bid price: P_bid[r, t] ∈ [0.8 * P_prev, 1.2 * P_prev] (IEX constraint)
- Bid quantity: E_bid[r, t] (continuous)

**Reward Function:**
```python
reward = (P_cleared * E_accepted) - (C_storage + C_transmission) - penalty_unserved
```

**DQN Architecture:**
```
State → Dense(128, ReLU) → Dense(64, ReLU) → Q-values(action_bins)
```

**Training:**
- Experience replay buffer: 100,000 transitions
- Target network update: every 1000 steps
- Exploration: ε-greedy (ε decay from 1.0 to 0.1)

**Fallback (Current Implementation):**
- Use expected market clearing price from historical IEX data
- Apply ±20% bounds per IEX rules

---

## 4. Weather Risk Management

### Approach: **Scenario-Based Robust Optimization**

**Scenario Generation:**
1. Generate 100 weather scenarios via Monte Carlo sampling
2. Each scenario perturbs solar/wind forecasts:
   ```python
   G_scenario[s] = G_forecast * (1 + ε[s])
   where ε[s] ~ N(0, σ_forecast)
   ```

3. Scenario probabilities based on weather model ensemble spread

**Risk Metrics:**
- **Conditional Value-at-Risk (CVaR):** Minimize worst-case losses in bottom 10% scenarios
- **Reliability under uncertainty:** Ensure ≥90% of scenarios meet reliability target

**Integration with Optimization:**
```
Objective: max Σ prob[s] * Revenue[s] - λ * CVaR_0.1

Constraints: For each scenario s:
    - Energy balance
    - Storage dynamics
    - Reserve requirement
```

**Current Implementation (Simplified):**
- Use P90 conservative bounds: `G_P90 = μ - 1.28*σ`
- Acts as implicit worst-case scenario
- Computationally efficient for 24h horizons

---

## 5. Integration Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    Data Ingestion Layer                          │
│  (Weather APIs, SCADA, IEX Market Data, Historical Logs)        │
└──────────────────────┬──────────────────────────────────────────┘
                       │
         ┌─────────────┼─────────────┐
         │             │             │
    ┌────▼────┐   ┌───▼───┐   ┌────▼────┐
    │ Demand  │   │ Solar │   │  Wind   │
    │ LSTM    │   │LightGBM│   │  PINN   │
    │Forecast │   │Forecast│   │Forecast │
    └────┬────┘   └───┬───┘   └────┬────┘
         │            │            │
         └────────────┼────────────┘
                      │
              ┌───────▼────────┐
              │  Forecast      │
              │  Aggregator    │
              │ (μ, σ, P90)    │
              └───────┬────────┘
                      │
         ┌────────────┼────────────┐
         │                         │
    ┌────▼────┐            ┌──────▼──────┐
    │  Price  │            │   MILP      │
    │  DQN    │────────────│ Optimization│
    │Optimizer│  P_bid     │   Engine    │
    └─────────┘            └──────┬──────┘
                                  │
                   ┌──────────────┼──────────────┐
                   │              │              │
              ┌────▼────┐   ┌─────▼─────┐  ┌────▼────┐
              │Dispatch │   │ Storage   │  │Bidding  │
              │Commands │   │Schedule   │  │Strategy │
              └─────────┘   └───────────┘  └─────────┘
```

---

## 6. Model Performance Expectations

| Component | Metric | Target | Validation |
|-----------|--------|--------|------------|
| Demand Forecast | MAPE | <5% | Rolling 7-day test |
| Solar Forecast | RMSE | <15% | Weather model ensemble |
| Wind Forecast | RMSE | <20% | NWP validation |
| Price Prediction | Accuracy@10% | >70% | IEX historical data |
| Overall Reliability | Actual vs Target | >95% | Real-time monitoring |

---

## 7. Production Deployment Considerations

**Real-Time Updates:**
- Forecast refresh: Every 1 hour (rolling horizon)
- Optimization solve: Every hour (15-minute window)
- Bidding submission: 30 min before gate closure

**Monitoring:**
- Forecast vs actual tracking (drift detection)
- Model retraining: Weekly (demand), Monthly (generation)
- A/B testing for price optimizer

**Fail-Safe:**
- Fallback to rule-based dispatch if optimization fails
- Manual override capability for operators
- Alert system for anomaly detection

---

**Note:** This framework provides the blueprint for production deployment. The current implementation uses synthetic data generators (`data_generator.py`) that simulate these ML outputs to demonstrate the optimization engine's effectiveness.
