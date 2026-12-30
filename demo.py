import sys

sys.path.insert(0, "src")
from chaos.experiment import naive, resilient, run
from chaos.faults import FAULTS

print(f"{'fault':<14}{'naive':>8}{'resilient':>12}   (passes out of 50)")
for name in FAULTS:
    print(f"{name:<14}{run(naive, [name]):>8}{run(resilient, [name]):>12}")
print(f"{'all combined':<14}{run(naive, FAULTS):>8}{run(resilient, FAULTS):>12}")
