"""Two offline games for the eight-key controller. Time is monotonic seconds."""

import random

# Single source for the LCD picker and the spoken inventory.
MENU = (
    ("Daisy Dash", "Eat daisies and avoid your tail"),
    ("Pairs", "Match all six pairs of cards"),
)


class DaisyDash:
    """Grow a caterpillar, one daisy at a time."""

    width, height = 24, 12

    def __init__(self):
        self.body = [(7, 6), (6, 6), (5, 6)]
        self.heading = (1, 0)
        self.turns = []
        self.flower = (14, 6)
        self.state = "Ready"
        self.due = 0

    @property
    def score(self):
        return len(self.body) - 3

    @property
    def period(self):
        return max(0.14, 0.32 - self.score * 0.01)

    def pause(self):
        if self.state == "Playing":
            self.state = "Paused"
            self.turns.clear()

    def enter(self, now):
        if self.state == "Playing":
            self.pause()
        else:
            if self.state in ("Game over", "You won"):
                self.__init__()
            self.state = "Playing"
            self.due = now + self.period

    def turn(self, direction, now):
        if self.state == "Ready":
            self.enter(now)
        if self.state != "Playing" or len(self.turns) == 2:
            return
        dx, dy = self.turns[-1] if self.turns else self.heading
        if direction not in ((dx, dy), (-dx, -dy)):
            self.turns.append(direction)

    def tick(self, now):
        if self.state != "Playing" or now < self.due:
            return False
        if self.turns:
            self.heading = self.turns.pop(0)
        x, y = self.body[0]
        dx, dy = self.heading
        x, y = x + dx, y + dy
        if not (0 <= x < self.width and 0 <= y < self.height) or (x, y) in self.body[:-1]:
            self.state = "Game over"
            return True
        self.body.insert(0, (x, y))
        if (x, y) == self.flower:
            occupied = set(self.body)
            empty = [
                (i, j)
                for j in range(self.height)
                for i in range(self.width)
                if (i, j) not in occupied
            ]
            if not empty:
                self.state, self.flower = "You won", None
                return True
            self.flower = random.choice(empty)
        else:
            self.body.pop()
        self.due = now + self.period
        return True


class Pairs:
    """Six pairs, twelve shuffled cards. Wrong guesses stay visible briefly."""

    def __init__(self):
        self.deck = list(range(6)) * 2
        random.shuffle(self.deck)
        self.pos = 0
        self.moves = 0
        self.flipped = []
        self.found = set()
        self.due = 0

    @property
    def won(self):
        return len(self.found) == len(self.deck)

    def enter(self, now):
        if self.won:
            self.__init__()
        elif (
            len(self.flipped) < 2
            and self.pos not in self.found
            and self.pos not in self.flipped
        ):
            self.flipped.append(self.pos)
            if len(self.flipped) == 2:
                self.moves += 1
                a, b = self.flipped
                if self.deck[a] == self.deck[b]:
                    self.found.update(self.flipped)
                    self.flipped.clear()
                else:
                    self.due = now + 0.95

    def tick(self, now):
        if len(self.flipped) != 2 or now < self.due:
            return False
        self.flipped.clear()
        return True
