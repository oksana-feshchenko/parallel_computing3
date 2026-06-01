import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from race_condition.race_condition import run_race_condition_demo
from deadlock.deadlock import run_deadlock_demo
from solution.solution import run_solution_demo


def main() -> None:
    print("ЗАДАЧА 1: DEADLOCK та RACE CONDITION")
 
    run_race_condition_demo()
    run_deadlock_demo()
    run_solution_demo()

if __name__ == "__main__":
    main()
