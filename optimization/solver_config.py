"""
Solver configuration for the optimization engine
"""
import pulp
from data.config import SOLVER_TIME_LIMIT

def get_solver():
    # Use CBC (default with PuLP); set time limit if supported
    try:
        solver = pulp.PULP_CBC_CMD(msg=False, timeLimit=SOLVER_TIME_LIMIT)
    except Exception:
        solver = pulp.PULP_CBC_CMD(msg=False)
    return solver
