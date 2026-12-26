import time, multiprocessing as mp
def work(_=None):
    t = time.perf_counter(); x = 0
    for i in range(12_000_000): x += i * i % 7
    return time.perf_counter() - t
if __name__ == "__main__":
    s = work()
    t = time.perf_counter()
    with mp.Pool(16) as p: p.map(work, range(16))
    print(f"{s:.2f}/{time.perf_counter() - t:.2f}")
