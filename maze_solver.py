#!/usr/bin/env python3
"""
Auto-solver for Shaastra misc/Maze_puzzle  (nc 34.14.161.157 5002)

Strategy: depth-first search over the maze using relative coordinates.
  - "wall"  -> direction blocked, try another
  - "moved" -> new cell; explore it, then step back the opposite way
  - "death" -> remember that (cell, direction) is deadly, reconnect,
               replay the known-safe path from the start, and continue
  - flag    -> print it and stop

The server's exact wording is unknown, so classification is keyword-based.
Run with -v first: it prints every raw response so you can adjust the
keyword lists below if something is misclassified.

Usage:  python3 maze_solver.py [-v] [host] [port]
"""
import re, socket, sys, time

HOST, PORT = "34.14.161.157", 5002
VERBOSE = False

FLAG_RE   = re.compile(rb"Shaastra\{[^}]*\}")
WALL_KW   = [b"wall", b"blocked", b"can't", b"cannot", b"bump", b"no way", b"invalid move"]
DEATH_KW  = [b"dead", b"died", b"die", b"game over", b"trap", b"fell", b"killed",
             b"lost", b"eaten", b"boom", b"lava", b"pit", b"you lose", b"failed"]

DIRS = {"w": (0, -1), "s": (0, 1), "a": (-1, 0), "d": (1, 0)}
OPP  = {"w": "s", "s": "w", "a": "d", "d": "a"}


class Conn:
    def __init__(self):
        self.s = socket.create_connection((HOST, PORT), timeout=10)
        self.s.settimeout(1.5)
        self.closed = False
        banner = self.recv()
        if VERBOSE:
            print("[banner]", banner.decode(errors="replace"))
        self.check_flag(banner)

    def recv(self, wait=1.5):
        data, end = b"", time.time() + wait
        while time.time() < end:
            try:
                chunk = self.s.recv(4096)
                if not chunk:
                    self.closed = True
                    break
                data += chunk
                end = time.time() + 0.3   # keep reading briefly after data arrives
            except socket.timeout:
                if data:
                    break
        return data

    def send(self, c):
        try:
            self.s.sendall(c.encode() + b"\n")
        except OSError:
            self.closed = True
            return b""
        r = self.recv()
        if VERBOSE:
            print(f"[{c}]", r.decode(errors="replace").strip())
        self.check_flag(r)
        return r

    @staticmethod
    def check_flag(data):
        m = FLAG_RE.search(data)
        if m:
            print("\n*** FLAG:", m.group().decode(), "***")
            sys.exit(0)


def classify(resp, conn):
    low = resp.lower()
    if conn.closed or any(k in low for k in DEATH_KW):
        return "death"
    if any(k in low for k in WALL_KW):
        return "wall"
    return "moved"


def connect_and_replay(path):
    """New connection, then walk the known-safe path from the start."""
    while True:
        try:
            c = Conn()
            for d in path:
                r = c.send(d)
                if classify(r, c) != "moved":
                    raise RuntimeError(f"replay diverged at '{d}': {r!r}")
            return c
        except (OSError, RuntimeError) as e:
            print("[!] reconnect:", e)
            time.sleep(1)


def main():
    global VERBOSE, HOST, PORT
    args = [a for a in sys.argv[1:] if a != "-v"]
    VERBOSE = "-v" in sys.argv
    if args: HOST = args[0]
    if len(args) > 1: PORT = int(args[1])

    conn = connect_and_replay([])
    pos, path, visited = (0, 0), [], {(0, 0)}
    bad = set()                      # (cell, dir) that are walls or deadly
    stack = [list("wasd")]           # directions left to try at each depth

    while stack:
        if not stack[-1]:            # dead end: back up
            stack.pop()
            if not path:
                break
            back = OPP[path.pop()]
            conn.send(back)
            dx, dy = DIRS[back]; pos = (pos[0] + dx, pos[1] + dy)
            continue

        d = stack[-1].pop(0)
        dx, dy = DIRS[d]; nxt = (pos[0] + dx, pos[1] + dy)
        if (pos, d) in bad or nxt in visited:
            continue

        r = conn.send(d)
        kind = classify(r, conn)
        if kind == "wall":
            bad.add((pos, d))
        elif kind == "death":
            print(f"[x] death at {pos} going '{d}' -> marked; replaying {len(path)} steps")
            bad.add((pos, d))
            conn = connect_and_replay(path)
        else:
            pos = nxt; path.append(d); visited.add(pos)
            stack.append([x for x in "wasd" if x != OPP[d]])
            print(f"[+] {pos}  depth={len(path)}", end="\r")

    print("\nExplored everything reachable without finding a flag. "
          "Re-run with -v and check the keyword lists.")


if __name__ == "__main__":
    main()
