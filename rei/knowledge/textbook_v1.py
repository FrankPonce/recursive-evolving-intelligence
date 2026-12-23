"""A textbook of 100 standard functions on lists of integers, most useful first.

Every function is total and deterministic and never changes its input. A second
argument k, where present, is a small integer; a size or step k below 1 counts as 1
and a number of items k below 0 counts as 0. FUNCTIONS lists all entries in order.
"""
from collections import Counter
from itertools import accumulate, groupby
from math import gcd, isqrt, prod

FUNCTIONS = []


def entry(returns, doc, param=False):
    def register(fn):
        FUNCTIONS.append({"name": fn.__name__, "fn": fn, "param": param,
                          "returns": returns, "doc": doc})
        return fn
    return register


@entry("list", "Keep only the first occurrence of each value, in the original order; empty gives empty.")
def unique(xs):
    return list(dict.fromkeys(xs))


@entry("list", "Sort the items from largest to smallest, keeping duplicates; empty gives empty.")
def sort_descending(xs):
    return sorted(xs, reverse=True)


@entry("list", "Replace each item by the sum of all items up to and including it; empty gives empty.")
def running_sums(xs):
    return list(accumulate(xs))


@entry("list", "Keep the items strictly greater than k, in order; empty gives empty.", param=True)
def keep_greater_than(xs, k):
    return [x for x in xs if x > k]


@entry("list", "List each item after the first minus the item before it; fewer than two items give empty.")
def adjacent_differences(xs):
    return [b - a for a, b in zip(xs, xs[1:])]


@entry("list", "Keep the items that are multiples of k, in order, where for k = 0 only zeros are multiples; empty gives empty.", param=True)
def keep_multiples_of(xs, k):
    return [x for x in xs if (x % k == 0 if k else x == 0)]


@entry("int", "Count how many items are equal to k; empty gives 0.", param=True)
def count_equal_to(xs, k):
    return sum(1 for x in xs if x == k)


@entry("list", "Remove every item equal to k and keep the rest in order; empty gives empty.", param=True)
def remove_value(xs, k):
    return [x for x in xs if x != k]


@entry("list", "Move the first k items to the end, wrapping around when k exceeds the length; empty gives empty.", param=True)
def rotate_left(xs, k):
    if not xs:
        return []
    k %= len(xs)
    return xs[k:] + xs[:k]


@entry("list", "Keep the items at positions 0, k, 2k and so on, counting from 0, with k below 1 treated as 1; empty gives empty.", param=True)
def every_kth(xs, k):
    return xs[::max(1, k)]


@entry("list", "Replace each run of equal adjacent items by a single copy; empty gives empty.")
def collapse_runs(xs):
    return [value for value, _ in groupby(xs)]


@entry("int", "Count the different values in the list; empty gives 0.")
def count_distinct(xs):
    return len(set(xs))


@entry("list", "Keep the odd items, including negative odd ones, in order; empty gives empty.")
def keep_odd(xs):
    return [x for x in xs if x % 2 == 1]


@entry("list", "Add to each item its own position, counting from 0; empty gives empty.")
def add_positions(xs):
    return [x + i for i, x in enumerate(xs)]


@entry("list", "Multiply each item by k; empty gives empty.", param=True)
def scale(xs, k):
    return [x * k for x in xs]


@entry("list", "List the k largest items from largest to smallest, or all items if there are fewer than k.", param=True)
def largest_k(xs, k):
    return sorted(xs, reverse=True)[:max(0, k)]


@entry("list", "Replace each item by the largest item up to and including it; empty gives empty.")
def running_max(xs):
    return list(accumulate(xs, max))


@entry("list", "Keep the items strictly greater than the exact average of the list, in order; empty gives empty.")
def keep_above_mean(xs):
    total, n = sum(xs), len(xs)
    return [x for x in xs if x * n > total]


@entry("list", "Replace each item by the number of times its value occurs in the whole list; empty gives empty.")
def frequencies(xs):
    counts = Counter(xs)
    return [counts[x] for x in xs]


@entry("list", "List once each value that occurs at least twice, in order of first occurrence; empty gives empty.")
def repeated_values(xs):
    return [x for x, c in Counter(xs).items() if c > 1]


@entry("list", "Keep the last k items in their original order, or all items if there are fewer than k.", param=True)
def last_k(xs, k):
    return xs[max(0, len(xs) - max(0, k)):]


@entry("list", "List the sum of every block of k adjacent items, left to right with overlaps, with k below 1 treated as 1; a list shorter than k gives empty.", param=True)
def window_sums(xs, k):
    k = max(1, k)
    return [sum(xs[i:i + k]) for i in range(len(xs) - k + 1)]


@entry("list", "List in increasing order the positions, counting from 0, of the items equal to k; none gives empty.", param=True)
def positions_of(xs, k):
    return [i for i, x in enumerate(xs) if x == k]


@entry("int", "Return the value that occurs most often, taking the one that appears first on a tie; empty gives 0.")
def most_common(xs):
    return max(xs, key=xs.count) if xs else 0


@entry("list", "List the length of each run of equal adjacent items, in order; empty gives empty.")
def run_lengths(xs):
    return [len(list(run)) for _, run in groupby(xs)]


@entry("list", "Remove the item at position k, counting from 0; if there is no such position the list is unchanged.", param=True)
def delete_at(xs, k):
    return [x for i, x in enumerate(xs) if i != k]


@entry("list", "Replace each item by k adjacent copies of it, so that k = 0 gives empty; empty gives empty.", param=True)
def repeat_each(xs, k):
    return [x for x in xs for _ in range(k)]


@entry("list", "Follow the list by its own reversal, which makes a palindrome of twice the length; empty gives empty.")
def append_reversed(xs):
    return xs + xs[::-1]


@entry("list", "Subtract the smallest item from every item; empty gives empty.")
def subtract_min(xs):
    low = min(xs, default=0)
    return [x - low for x in xs]


@entry("list", "Sort the items, keeping duplicates, by how often their value occurs, most often first, with tied values in order of first occurrence; empty gives empty.")
def sort_by_frequency(xs):
    return sorted(xs, key=lambda x: (-xs.count(x), xs.index(x)))


@entry("list", "Cut the list into consecutive blocks of k items, the last possibly shorter, and reverse each block in place, with k below 1 treated as 1; empty gives empty.", param=True)
def reverse_chunks(xs, k):
    k = max(1, k)
    return [x for i in range(0, len(xs), k) for x in xs[i:i + k][::-1]]


@entry("list", "Replace each item by its remainder on division by k, which is never negative for positive k; k = 0 leaves the list unchanged.", param=True)
def remainders(xs, k):
    return [x % k if k else x for x in xs]


@entry("list", "Halve each even item and leave each odd item unchanged; empty gives empty.")
def halve_evens(xs):
    return [x // 2 if x % 2 == 0 else x for x in xs]


@entry("int", "Multiply all items together; empty gives 1.")
def product(xs):
    return prod(xs)


@entry("int", "Return the item at position k, counting from 0; if there is no such position the result is 0.", param=True)
def item_at(xs, k):
    return xs[k] if 0 <= k < len(xs) else 0


@entry("int", "Return the largest item minus the smallest item; empty gives 0.")
def spread(xs):
    return max(xs) - min(xs) if xs else 0


@entry("list", "Cut the list into consecutive blocks of k items, the last possibly shorter, and list the sum of each block, with k below 1 treated as 1; empty gives empty.", param=True)
def chunk_sums(xs, k):
    k = max(1, k)
    return [sum(xs[i:i + k]) for i in range(0, len(xs), k)]


@entry("list", "Keep the items whose value occurs exactly once in the list, in order; empty gives empty.")
def values_occurring_once(xs):
    return [x for x in xs if xs.count(x) == 1]


@entry("list", "Remove the first item and the last item; fewer than three items give empty.")
def trim_ends(xs):
    return xs[1:-1]


@entry("list", "Replace each item by the sum of its decimal digits, ignoring a minus sign; empty gives empty.")
def digit_sums(xs):
    return [sum(int(d) for d in str(abs(x))) for x in xs]


@entry("list", "Put all even items first and all odd items after them, each group in its original order; empty gives empty.")
def evens_then_odds(xs):
    return sorted(xs, key=lambda x: x % 2)


@entry("list", "Cut the list in two halves, the first one longer by one if the length is odd, and take items alternately from the first and second half; empty gives empty.")
def interleave_halves(xs):
    half = (len(xs) + 1) // 2
    out = xs[:]
    out[::2], out[1::2] = xs[:half], xs[half:]
    return out


@entry("int", "Return the position, counting from 0, of the first occurrence of the largest item; empty gives -1.")
def position_of_max(xs):
    return xs.index(max(xs)) if xs else -1


@entry("list", "Keep the items before the first item equal to k; if k does not occur the whole list is kept.", param=True)
def before_value(xs, k):
    return xs[:xs.index(k)] if k in xs else xs[:]


@entry("list", "Insert the value k between every two adjacent items; fewer than two items are unchanged.", param=True)
def intersperse(xs, k):
    return [y for x in xs for y in (k, x)][1:]


@entry("list", "Replace each item greater than k by k and leave the others unchanged; empty gives empty.", param=True)
def cap_at(xs, k):
    return [min(x, k) for x in xs]


@entry("list", "Keep the items strictly greater than both of their neighbors, never the first or last item; fewer than three items give empty.")
def local_maxima(xs):
    return [b for a, b, c in zip(xs, xs[1:], xs[2:]) if a < b > c]


@entry("list", "Replace each item by the number of different values in the list that are smaller than it, so the smallest becomes 0; empty gives empty.")
def dense_ranks(xs):
    order = sorted(set(xs))
    return [order.index(x) for x in xs]


@entry("list", "Return the numbers 1, 2, 3 and so on up to the length of the list; empty gives empty.")
def one_to_length(xs):
    return list(range(1, len(xs) + 1))


@entry("int", "Return the length of the longest run of equal adjacent items; empty gives 0.")
def longest_run_length(xs):
    return max((len(list(run)) for _, run in groupby(xs)), default=0)


# ---------------------------------------------------------------- second half


@entry("list", "Replace each item by its square; empty gives empty.")
def squares(xs):
    return [x * x for x in xs]


@entry("list", "Keep the items strictly less than k, in order; empty gives empty.", param=True)
def keep_less_than(xs, k):
    return [x for x in xs if x < k]


@entry("list", "Replace each item by the smallest item up to and including it; empty gives empty.")
def running_min(xs):
    return list(accumulate(xs, min))


@entry("list", "Remove the last k items and keep the rest in order; fewer than k items give empty.", param=True)
def drop_last_k(xs, k):
    return xs[:max(0, len(xs) - max(0, k))]


@entry("int", "Return the second largest different value; fewer than two different values give 0.")
def second_largest(xs):
    values = sorted(set(xs))
    return values[-2] if len(values) > 1 else 0


@entry("int", "Return 1 if the list reads the same forwards and backwards and 0 otherwise; empty gives 1.")
def is_palindrome(xs):
    return int(xs == xs[::-1])


@entry("list", "Keep the items after the first item equal to k; if k does not occur the result is empty.", param=True)
def after_value(xs, k):
    return xs[xs.index(k) + 1:] if k in xs else []


@entry("list", "Keep the items at positions 1, 3, 5 and so on, counting from 0; fewer than two items give empty.")
def odd_positions(xs):
    return xs[1::2]


@entry("list", "List the larger item of every two adjacent items, left to right with overlaps; fewer than two items give empty.")
def neighbor_maxima(xs):
    return [max(a, b) for a, b in zip(xs, xs[1:])]


@entry("list", "Sort the items by their distance from k, closest first, with ties in their original order; empty gives empty.", param=True)
def sort_by_distance(xs, k):
    return sorted(xs, key=lambda x: abs(x - k))


@entry("list", "Exchange the first item and the last item; fewer than two items are unchanged.")
def swap_ends(xs):
    return xs[-1:] + xs[1:-1] + xs[:1] if len(xs) > 1 else xs[:]


@entry("list", "Add to each item the item at the same distance from the other end, so a middle item is doubled; empty gives empty.")
def add_reversed(xs):
    return [a + b for a, b in zip(xs, xs[::-1])]


@entry("list", "Move every zero to the end and keep the other items in order; empty gives empty.")
def move_zeros_to_end(xs):
    return sorted(xs, key=lambda x: x == 0)


@entry("list", "Replace each item by its absolute value; empty gives empty.")
def absolute_values(xs):
    return [abs(x) for x in xs]


@entry("list", "For each run of equal adjacent items write its value and then its length, all in one flat list; empty gives empty.")
def encode_runs(xs):
    return [y for value, run in groupby(xs) for y in (value, len(list(run)))]


@entry("list", "Remove every occurrence of the smallest item and keep the rest in order; empty gives empty.")
def remove_smallest(xs):
    return [x for x in xs if x != min(xs)]


@entry("list", "List the positions, counting from 0, in the order that sorts the items from smallest to largest, with ties by position; empty gives empty.")
def sorting_positions(xs):
    return sorted(range(len(xs)), key=lambda i: xs[i])


@entry("list", "Replace each item by the sum of itself and all items after it; empty gives empty.")
def suffix_sums(xs):
    return [sum(xs[i:]) for i in range(len(xs))]


@entry("list", "Bring equal items next to each other, with the groups in order of first occurrence; empty gives empty.")
def group_equal(xs):
    return sorted(xs, key=xs.index)


@entry("list", "Replace each item by its decimal digits as separate items, ignoring a minus sign; empty gives empty.")
def split_digits(xs):
    return [int(d) for x in xs for d in str(abs(x))]


@entry("list", "Replace each item by the product of all items up to and including it; empty gives empty.")
def running_products(xs):
    return list(accumulate(xs, lambda a, b: a * b))


@entry("list", "Keep the prime numbers, in order, where numbers below 2 are not prime; empty gives empty.")
def keep_primes(xs):
    return [x for x in xs if x > 1 and all(x % d for d in range(2, isqrt(x) + 1))]


@entry("int", "Return the middle item of the sorted list, the lower of the two middle items if the length is even; empty gives 0.")
def median(xs):
    return sorted(xs)[(len(xs) - 1) // 2] if xs else 0


@entry("int", "Return the average of the items rounded down to an integer; empty gives 0.")
def floor_mean(xs):
    return sum(xs) // len(xs) if xs else 0


@entry("int", "Count the pairs of items at two different positions whose sum is k, each pair once; fewer than two items give 0.", param=True)
def count_pairs_summing_to(xs, k):
    return sum(1 for i, x in enumerate(xs) for y in xs[:i] if x + y == k)


@entry("list", "Replace each item by the nearest item after it that is strictly greater, or by -1 if there is none; empty gives empty.")
def next_greater(xs):
    return [next((y for y in xs[i + 1:] if y > x), -1) for i, x in enumerate(xs)]


@entry("list", "Replace each item by 1 if it is at least k and by 0 otherwise; empty gives empty.", param=True)
def at_least_flags(xs, k):
    return [int(x >= k) for x in xs]


@entry("list", "Cut the list in two halves, the second one longer by one if the length is odd, and put the second half before the first; empty gives empty.")
def swap_halves(xs):
    half = len(xs) // 2
    return xs[half:] + xs[:half]


@entry("int", "Return the first item minus the second plus the third and so on with alternating signs; empty gives 0.")
def alternating_sum(xs):
    return sum(xs[::2]) - sum(xs[1::2])


@entry("list", "For each item after the first write 1 if it is greater than the item before it, -1 if it is less and 0 if equal; fewer than two items give empty.")
def step_directions(xs):
    return [(b > a) - (b < a) for a, b in zip(xs, xs[1:])]


@entry("list", "Take in turn the smallest remaining item and the largest remaining item until none are left; empty gives empty.")
def alternate_low_high(xs):
    rest, out = sorted(xs), []
    while rest:
        out.append(rest.pop(0 if len(out) % 2 == 0 else -1))
    return out


@entry("list", "Keep the items strictly greater than every item before them, always including the first; empty gives empty.")
def new_records(xs):
    return [x for i, x in enumerate(xs) if all(y < x for y in xs[:i])]


@entry("list", "List the items at positions 0, 2, 4 and so on followed by those at positions 1, 3, 5 and so on; empty gives empty.")
def split_by_position_parity(xs):
    return xs[::2] + xs[1::2]


@entry("list", "Cut the list in two halves, the second one longer by one if the length is odd, and list once each value found in both, in order of occurrence in the first; empty gives empty.")
def shared_by_halves(xs):
    half = len(xs) // 2
    return [x for x in dict.fromkeys(xs[:half]) if x in xs[half:]]


@entry("list", "Return the longest block of adjacent items in which each item is strictly greater than the one before, taking the first on a tie; empty gives empty.")
def longest_increasing_block(xs):
    best, block = [], []
    for x in xs:
        block = block + [x] if block and x > block[-1] else [x]
        if len(block) > len(best):
            best = block
    return best


@entry("list", "Cut the list into consecutive blocks of k items, the last possibly shorter, and list the largest item of each block, with k below 1 treated as 1; empty gives empty.", param=True)
def chunk_maxima(xs, k):
    k = max(1, k)
    return [max(xs[i:i + k]) for i in range(0, len(xs), k)]


@entry("list", "Append k new items one at a time, each the sum of the last two items so far, or of the only item, or 0 for an empty list.", param=True)
def extend_by_last_two(xs, k):
    out = xs[:]
    for _ in range(k):
        out.append(sum(out[-2:]))
    return out


@entry("list", "Reverse the decimal digits of each item, dropping leading zeros and keeping the sign; empty gives empty.")
def reverse_digits(xs):
    return [int(str(abs(x))[::-1]) * (-1 if x < 0 else 1) for x in xs]


@entry("list", "Replace each item by the number of equal items before it, so a first occurrence becomes 0; empty gives empty.")
def earlier_occurrences(xs):
    return [xs[:i].count(x) for i, x in enumerate(xs)]


@entry("int", "Return the greatest common divisor of all items, never negative; empty or all zeros gives 0.")
def common_divisor(xs):
    return gcd(*xs)


@entry("int", "Count the pairs of positions where the earlier item is strictly greater than the later item; fewer than two items give 0.")
def count_inversions(xs):
    return sum(1 for i, x in enumerate(xs) for y in xs[:i] if y > x)


@entry("list", "Exchange the first occurrence of the smallest item with the first occurrence of the largest item; empty gives empty.")
def swap_min_and_max(xs):
    out = xs[:]
    if xs:
        i, j = xs.index(min(xs)), xs.index(max(xs))
        out[i], out[j] = out[j], out[i]
    return out


@entry("int", "Return the largest sum of any block of one or more adjacent items; empty gives 0.")
def largest_block_sum(xs):
    return max(accumulate(xs, lambda best, x: max(best + x, x)), default=0)


@entry("list", "Count in steps of one, up or down, from the first item to the last item inclusive, stopping after 100 numbers; empty gives empty.")
def count_first_to_last(xs):
    if not xs:
        return []
    step = 1 if xs[-1] >= xs[0] else -1
    return list(range(xs[0], xs[-1] + step, step)[:100])


@entry("list", "Replace each item by the item at the position it names, counting from 0 and wrapping around by the length; empty gives empty.")
def follow_positions(xs):
    return [xs[x % len(xs)] for x in xs]


@entry("list", "Return the numbers that start at the first item and grow by k each time, as many as the list has items; empty gives empty.", param=True)
def progression_from_first(xs, k):
    return [xs[0] + i * k for i in range(len(xs))]


@entry("list", "Replace each item by the average, rounded down, of itself and its immediate neighbors where they exist; empty gives empty.")
def smooth(xs):
    windows = [xs[max(0, i - 1):i + 2] for i in range(len(xs))]
    return [sum(w) // len(w) for w in windows]


@entry("int", "Read the items as decimal digits, starting from 0 and repeatedly multiplying by 10 and adding the next item; empty gives 0.")
def number_from_digits(xs):
    total = 0
    for x in xs:
        total = total * 10 + x
    return total


@entry("list", "Replace each item by the number of positive divisors of its absolute value, with 0 for zero; empty gives empty.")
def divisor_counts(xs):
    def count(n):
        return sum(1 + (d * d != n) for d in range(1, isqrt(n) + 1) if n % d == 0)
    return [count(abs(x)) for x in xs]


@entry("list", "Replace each zero by the nearest nonzero item before it, or leave it 0 if there is none; empty gives empty.")
def fill_zeros_forward(xs):
    return list(accumulate(xs, lambda last, x: x or last))
