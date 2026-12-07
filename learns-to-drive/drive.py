import math, random

HALF, SPEED, REACH = 1.5, 0.25, 6.0
LOOKS = (-1.2, -0.6, 0.0, 0.6, 1.2)      # five directions it looks in
WOBBLE = 0.1                             # how shaky the teacher's hands are

# 1. THE ROAD: a wobbly ring. bends = (how many, how big)
def middle(angle, bends):
    return 10 + sum(size * math.sin(count * angle) for count, size in bends)

def on_road(x, y, bends):
    return abs(math.hypot(x, y) - middle(math.atan2(y, x), bends)) < HALF

# 2. THE EYES: five looks. Each one answers "how far until the edge?"
def see(x, y, heading, bends):
    sees = []
    for look in LOOKS:
        far, a = 0.0, heading + look
        while far < REACH and on_road(x + far * math.cos(a), y + far * math.sin(a), bends):
            far += 0.25
        sees.append(far / REACH)
    return sees + [1.0]

# 3. THE TEACHER: it cheats. It knows the map and aims at the middle of the road.
def teacher(x, y, heading, bends, way):
    a = math.atan2(y, x) + way * 0.25
    aim_x, aim_y = middle(a, bends) * math.cos(a), middle(a, bends) * math.sin(a)
    turn = math.atan2(aim_y - y, aim_x - x) - heading
    return max(-0.2, min(0.2, (turn + math.pi) % (2 * math.pi) - math.pi))

# 4. THE STUDENT: six numbers. What it sees, times its numbers, is how hard it steers.
def student(brain, sees):
    return sum(number * saw for number, saw in zip(brain, sees))

# 5. ONE DRIVE: in a lesson the teacher steers and the student guesses along.
def drive(bends, brain, lesson=False, way=1, laps=5):
    x, y, heading, done = middle(0, bends), 0.0, way * math.pi / 2, 0.0
    while on_road(x, y, bends) and abs(done) < laps:
        sees = see(x, y, heading, bends)
        guess, answer = student(brain, sees), teacher(x, y, heading, bends, way)
        if lesson:
            for i in range(6):                       # guess, compare, nudge
                brain[i] += 0.2 * (answer - guess) * sees[i]
            steer = answer + random.gauss(0, WOBBLE)
        else:
            steer = guess
        heading += max(-0.2, min(0.2, steer))
        before = math.atan2(y, x)
        x, y = x + SPEED * math.cos(heading), y + SPEED * math.sin(heading)
        turn = math.atan2(y, x) - before
        done += ((turn + math.pi) % (2 * math.pi) - math.pi) / (2 * math.pi)
    return "5 laps, no crash" if abs(done) >= laps else f"crashed after {abs(done):.1f} laps"

# RUN: two laps of lessons, then the student drives alone
if __name__ == "__main__":
    random.seed(1)
    HOME, NEW = [(3, 1.5)], [(2, 2.0), (5, 0.8)]
    brain = [0.0] * 6
    print("before any lesson:", drive(HOME, brain))
    drive(HOME, brain, lesson=True, laps=2)
    print("brain:", [round(number, 2) for number in brain])
    print("the road it learned on:", drive(HOME, brain))
    print("a road it has never seen:", drive(NEW, brain))
    print("the same road, backwards:", drive(NEW, brain, way=-1))
