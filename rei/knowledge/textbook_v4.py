import heapq
import itertools
import math
import re
from bisect import bisect_left
from collections import Counter

FUNCTIONS = []


def entry(part, args, returns, doc):
    def register(fn):
        FUNCTIONS.append({
            "name": fn.__name__,
            "fn": fn,
            "part": part,
            "args": args,
            "returns": returns,
            "doc": doc,
        })
        return fn
    return register


# ---------------------------------------------------------------------------
# PART "counting, bits and polynomials"
# ---------------------------------------------------------------------------

@entry("counting, bits and polynomials", ["int", "int"], "int",
       "Returns how many ways there are to choose k items out of n when order does not matter; 0 if n or k is negative or k is greater than n.")
def binomial_coefficient(n, k):
    if n < 0 or k < 0:
        return 0
    return math.comb(n, k)


@entry("counting, bits and polynomials", ["int", "int"], "int",
       "Returns how many ordered selections of k different items out of n there are; 0 if n or k is negative or k is greater than n.")
def count_arrangements(n, k):
    if n < 0 or k < 0:
        return 0
    return math.perm(n, k)


@entry("counting, bits and polynomials", ["int"], "list[int]",
       "Returns row n of Pascal's triangle, where each number is the sum of the two above it and row 0 is [1]; a negative n gives an empty list.")
def pascal_row(n):
    if n < 0:
        return []
    row = [1]
    for k in range(n):
        row.append(row[-1] * (n - k) // (k + 1))
    return row


@entry("counting, bits and polynomials", ["int"], "int",
       "Returns how many ones the binary form of a number has; the sign of a negative number is ignored.")
def count_one_bits(number):
    return abs(number).bit_count()


@entry("counting, bits and polynomials", ["int", "int"], "int",
       "Returns the binary digit (0 or 1) of a number at a position counted from the right starting at 0; negative numbers are read in two's complement, and a negative position gives 0.")
def get_bit(number, position):
    if position < 0:
        return 0
    return (number >> position) & 1


@entry("counting, bits and polynomials", ["int", "int"], "int",
       "Returns the number with the binary digit at a position (counted from the right starting at 0) set to one; negative numbers are read in two's complement, and a negative position changes nothing.")
def set_bit(number, position):
    if position < 0:
        return number
    return number | (1 << position)


@entry("counting, bits and polynomials", ["int", "int"], "int",
       "Returns the number with the binary digit at a position (counted from the right starting at 0) set to zero; negative numbers are read in two's complement, and a negative position changes nothing.")
def clear_bit(number, position):
    if position < 0:
        return number
    return number & ~(1 << position)


@entry("counting, bits and polynomials", ["int", "int"], "int",
       "Returns the number with the binary digit at a position (counted from the right starting at 0) reversed; negative numbers are read in two's complement, and a negative position changes nothing.")
def toggle_bit(number, position):
    if position < 0:
        return number
    return number ^ (1 << position)


@entry("counting, bits and polynomials", ["int"], "bool",
       "Returns whether a number is two raised to a whole power (1, 2, 4, 8, ...); zero and negative numbers give False.")
def is_power_of_two(number):
    return number > 0 and number & (number - 1) == 0


@entry("counting, bits and polynomials", ["list[float]", "float"], "float",
       "Returns the value at x of a polynomial whose coefficients are listed from the constant term upwards; no coefficients give 0.0, and so does a value too large for a decimal number.")
def evaluate_polynomial(coefficients, x):
    value = 0.0
    for coefficient in reversed(coefficients):
        value = value * x + coefficient
    return float(value) if math.isfinite(value) else 0.0


@entry("counting, bits and polynomials", ["list[float]", "list[float]"], "list[float]",
       "Returns the coefficients of the sum of two polynomials, listed from the constant term upwards; the result is as long as the longer list, and zeros at the end are kept.")
def add_polynomials(first, second):
    return [float(a + b) for a, b in itertools.zip_longest(first, second, fillvalue=0.0)]


@entry("counting, bits and polynomials", ["list[float]", "list[float]"], "list[float]",
       "Returns the coefficients of the product of two polynomials, listed from the constant term upwards; zeros at the end are kept, and an empty list on either side gives an empty list.")
def multiply_polynomials(first, second):
    if not first or not second:
        return []
    product = [0.0] * (len(first) + len(second) - 1)
    for i, a in enumerate(first):
        for j, b in enumerate(second):
            product[i + j] += a * b
    return product


@entry("counting, bits and polynomials", ["float", "float", "float"], "list[float]",
       "Returns the different real solutions of a*x*x + b*x + c = 0 in rising order; if a is 0 the equation b*x + c = 0 is solved, and an equation with no solution or with every number as solution gives an empty list.")
def solve_quadratic(a, b, c):
    if a == 0:
        roots = [-c / b] if b != 0 else []
    else:
        discriminant = b * b - 4 * a * c
        if discriminant < 0:
            return []
        root = math.sqrt(discriminant)
        roots = [(-b - root) / (2 * a), (-b + root) / (2 * a)]
    return sorted({float(x) + 0.0 for x in roots if math.isfinite(x)})


# ---------------------------------------------------------------------------
# PART "grids"
# ---------------------------------------------------------------------------

@entry("grids", ["list[int]", "int"], "list[tuple[int,...]]",
       "Returns every run of size neighbouring items from left to right; a size below 1 or above the length of the list gives an empty list.")
def sliding_windows(items, size):
    if size < 1:
        return []
    return [tuple(items[i:i + size]) for i in range(len(items) - size + 1)]


@entry("grids", ["list[tuple[int,...]]"], "list[int]",
       "Returns the sum of each row from top to bottom; an empty row has the sum 0, and no rows give an empty list.")
def row_sums(grid):
    return [sum(row) for row in grid]


@entry("grids", ["int", "int", "int"], "list[tuple[int,...]]",
       "Returns a grid with the given numbers of rows and columns filled with one value; negative numbers of rows or columns count as 0 and numbers above 100 count as 100.")
def make_grid(rows, columns, value):
    rows = min(max(rows, 0), 100)
    columns = min(max(columns, 0), 100)
    return [(value,) * columns for _ in range(rows)]


@entry("grids", ["list[tuple[int,...]]"], "tuple[int,int]",
       "Returns the number of rows and the number of columns of a grid; a grid without rows gives (0, 0).")
def grid_size(grid):
    return (len(grid), len(grid[0]) if grid else 0)


@entry("grids", ["list[tuple[int,...]]", "int", "int"], "int",
       "Returns the value at a row and column, both counted from 0; a position outside the grid gives 0.")
def get_cell(grid, row, column):
    if 0 <= row < len(grid) and 0 <= column < len(grid[row]):
        return grid[row][column]
    return 0


@entry("grids", ["list[tuple[int,...]]", "tuple[int,int]", "int"], "list[tuple[int,...]]",
       "Returns the grid with the value at a position (row, column), counted from 0, replaced; a position outside the grid gives an unchanged copy.")
def set_cell(grid, position, value):
    return [
        tuple(value if (r, c) == position else old for c, old in enumerate(row))
        for r, row in enumerate(grid)
    ]


@entry("grids", ["list[tuple[int,...]]", "int"], "list[int]",
       "Returns the values of one column, counted from 0, from top to bottom; a column outside the grid gives an empty list.")
def get_column(grid, column):
    return [row[column] for row in grid if 0 <= column < len(row)]


@entry("grids", ["list[tuple[int,...]]"], "list[int]",
       "Returns the sum of each column from left to right; a grid without cells gives an empty list.")
def column_sums(grid):
    return [sum(column) for column in zip(*grid)]


@entry("grids", ["list[tuple[int,...]]"], "int",
       "Returns the sum of all cells of a grid; a grid without cells gives 0.")
def grid_total(grid):
    return sum(row_sums(grid))


@entry("grids", ["list[tuple[int,...]]", "int", "int"], "bool",
       "Returns whether a row and a column, both counted from 0, lie inside the grid; negative numbers lie outside.")
def is_in_grid(grid, row, column):
    return 0 <= row < len(grid) and 0 <= column < len(grid[row])


@entry("grids", ["list[tuple[int,...]]", "int"], "tuple[int,int]",
       "Returns the row and column, counted from 0, of the first cell with a given value, reading row by row; (-1, -1) if there is none.")
def find_in_grid(grid, value):
    for r, row in enumerate(grid):
        if value in row:
            return (r, row.index(value))
    return (-1, -1)


@entry("grids", ["list[tuple[int,...]]", "int", "int"], "list[tuple[int,int]]",
       "Returns the positions directly above, below, left and right of a cell, in this order, that lie inside the grid; the cell itself may lie outside.")
def neighbor_positions(grid, row, column):
    rows, columns = grid_size(grid)
    around = [(row - 1, column), (row + 1, column), (row, column - 1), (row, column + 1)]
    return [(r, c) for r, c in around if 0 <= r < rows and 0 <= c < columns]


@entry("grids", ["list[tuple[int,...]]", "int", "int"], "int",
       "Returns how many of the up to eight cells around a position are not zero; the position's own cell is not counted, and cells outside the grid count as zero.")
def count_neighbors(grid, row, column):
    return sum(
        1
        for r in range(row - 1, row + 2)
        for c in range(column - 1, column + 2)
        if (r, c) != (row, column) and get_cell(grid, r, c) != 0
    )


@entry("grids", ["list[tuple[int,...]]"], "list[int]",
       "Returns the values from the top left corner diagonally down to the right; in a grid that is not square it stops at the last row or column, whichever comes first.")
def main_diagonal(grid):
    return [row[i] for i, row in enumerate(grid) if i < len(row)]


@entry("grids", ["list[tuple[int,...]]"], "list[tuple[int,...]]",
       "Returns the grid with rows and columns exchanged; a grid without cells gives an empty list.")
def transpose(grid):
    return list(zip(*grid))


@entry("grids", ["list[tuple[int,...]]"], "list[tuple[int,...]]",
       "Returns the grid turned a quarter turn clockwise; a grid without cells gives an empty list.")
def rotate_grid(grid):
    return transpose(grid[::-1])


@entry("grids", ["list[tuple[int,...]]"], "list[tuple[int,...]]",
       "Returns the grid with every row in opposite order; no rows give an empty list.")
def mirror_grid(grid):
    return [tuple(row[::-1]) for row in grid]


@entry("grids", ["list[tuple[int,...]]"], "bool",
       "Returns whether the grid has as many columns in every row as it has rows; a grid without rows counts as square.")
def is_square_grid(grid):
    return all(len(row) == len(grid) for row in grid)


@entry("grids", ["list[tuple[int,...]]"], "bool",
       "Returns whether a matrix equals itself with rows and columns exchanged; a matrix that is not square gives False, one without rows gives True.")
def is_symmetric_matrix(matrix):
    return is_square_grid(matrix) and transpose(matrix) == matrix


@entry("grids", ["int"], "list[tuple[int,...]]",
       "Returns the square matrix of size n with ones on the main diagonal and zeros elsewhere; n of 0 or less gives an empty list, and n above 100 counts as 100.")
def identity_matrix(n):
    n = min(n, 100)
    return [tuple(1 if r == c else 0 for c in range(n)) for r in range(n)]


@entry("grids", ["list[tuple[int,...]]", "list[tuple[int,...]]"], "list[tuple[int,...]]",
       "Returns the matrix of sums of the cells at the same positions; matrices of different sizes give an empty list.")
def add_matrices(first, second):
    if grid_size(first) != grid_size(second):
        return []
    return [tuple(a + b for a, b in zip(r, s)) for r, s in zip(first, second)]


@entry("grids", ["list[tuple[int,...]]", "int"], "list[tuple[int,...]]",
       "Returns the matrix with every cell multiplied by a number; no rows give an empty list.")
def scale_matrix(matrix, factor):
    return [tuple(value * factor for value in row) for row in matrix]


@entry("grids", ["list[tuple[int,...]]", "list[int]"], "list[int]",
       "Returns the dot product of each row with a vector; if the vector is not as long as the rows, or there are no rows, the result is an empty list.")
def multiply_matrix_vector(matrix, vector):
    if grid_size(matrix)[1] != len(vector):
        return []
    return [math.sumprod(row, vector) for row in matrix]


@entry("grids", ["list[tuple[int,...]]", "list[tuple[int,...]]"], "list[tuple[int,...]]",
       "Returns the matrix product of two matrices; if the first does not have as many columns as the second has rows, the result is an empty list.")
def multiply_matrices(first, second):
    if grid_size(first)[1] != len(second):
        return []
    columns = transpose(second)
    return [tuple(math.sumprod(row, column) for column in columns) for row in first]


@entry("grids", ["int"], "list[tuple[int,...]]",
       "Returns the grid whose cells are the products of row and column numbers from 1 to n; n of 0 or less gives an empty list, and n above 100 counts as 100.")
def multiplication_table(n):
    numbers = range(1, min(n, 100) + 1)
    return [tuple(r * c for c in numbers) for r in numbers]


# ---------------------------------------------------------------------------
# PART "search and selection"
# ---------------------------------------------------------------------------

@entry("search and selection", ["list[int]", "int"], "int",
       "Returns the first position of a value in a list sorted in rising order, found by halving, or -1 if it is not found; in an unsorted list a value may be missed.")
def binary_search(items, value):
    low, high = 0, len(items)
    while low < high:
        middle = (low + high) // 2
        if items[middle] < value:
            low = middle + 1
        else:
            high = middle
    return low if low < len(items) and items[low] == value else -1


@entry("search and selection", ["list[int]", "int"], "int",
       "Returns the first position in a sorted list whose item is not smaller than a value, found by halving; the length of the list if there is none, and for an unsorted list just the position where the halving ends.")
def lower_bound(items, value):
    low, high = 0, len(items)
    while low < high:
        middle = (low + high) // 2
        if items[middle] < value:
            low = middle + 1
        else:
            high = middle
    return low


@entry("search and selection", ["list[int]", "int"], "int",
       "Returns the first position in a sorted list whose item is greater than a value, found by halving; the length of the list if there is none, and for an unsorted list just the position where the halving ends.")
def upper_bound(items, value):
    low, high = 0, len(items)
    while low < high:
        middle = (low + high) // 2
        if items[middle] <= value:
            low = middle + 1
        else:
            high = middle
    return low


@entry("search and selection", ["list[int]", "int"], "int",
       "Returns the item of a list that is nearest to a value, the smaller one if two are equally near; the list need not be sorted, and an empty list gives 0.")
def closest_value(items, value):
    return min(items, key=lambda item: (abs(item - value), item), default=0)


@entry("search and selection", ["list[int]", "int"], "int",
       "Returns the item that would be at the k-th place after sorting in rising order, where k = 1 means the smallest; 0 if there is no such place.")
def kth_smallest(items, k):
    return sorted(items)[k - 1] if 1 <= k <= len(items) else 0


@entry("search and selection", ["list[int]", "int"], "list[int]",
       "Returns the sorted list with a value inserted at its proper place, after equal items; an unsorted list is sorted first.")
def insert_sorted(items, value):
    ordered = sorted(items)
    position = upper_bound(ordered, value)
    return ordered[:position] + [value] + ordered[position:]


@entry("search and selection", ["list[int]", "list[int]"], "list[int]",
       "Returns all items of two sorted lists, repeats included, as one sorted list; unsorted lists are sorted first.")
def merge_sorted(first, second):
    a, b = sorted(first), sorted(second)
    merged, i, j = [], 0, 0
    while i < len(a) and j < len(b):
        if a[i] <= b[j]:
            merged.append(a[i])
            i += 1
        else:
            merged.append(b[j])
            j += 1
    return merged + a[i:] + b[j:]


@entry("search and selection", ["list[int]", "int"], "tuple[list[int],list[int],list[int]]",
       "Returns three lists with the items smaller than, equal to and greater than a pivot, each in the original order; the pivot need not occur in the list.")
def partition_by_pivot(items, pivot):
    return (
        [item for item in items if item < pivot],
        [item for item in items if item == pivot],
        [item for item in items if item > pivot],
    )


@entry("search and selection", ["list[int]", "int"], "list[int]",
       "Returns the smallest-first heap with a value added at the end and moved up to its place; a list that is not a heap is first made into one.")
def heap_push(heap, value):
    result = list(heap)
    heapq.heapify(result)
    heapq.heappush(result, value)
    return result


@entry("search and selection", ["list[int]"], "tuple[int,list[int]]",
       "Returns the smallest value and the smallest-first heap without it; a list that is not a heap is first made into one, and an empty heap gives 0 and an empty list.")
def heap_pop(heap):
    rest = list(heap)
    if not rest:
        return (0, [])
    heapq.heapify(rest)
    smallest = heapq.heappop(rest)
    return (smallest, rest)


@entry("search and selection", ["list[int]"], "list[int]",
       "Returns the items rearranged into a smallest-first heap, so that no parent is greater than its children, by letting each parent sink from the last one to the first; an empty list stays empty.")
def build_heap(items):
    heap = list(items)
    heapq.heapify(heap)
    return heap


@entry("search and selection", ["list[int]"], "bool",
       "Returns whether no item is smaller than its parent, where the parent of position i is at (i - 1) // 2; lists with fewer than two items give True.")
def is_heap(items):
    return all(items[(i - 1) // 2] <= items[i] for i in range(1, len(items)))


@entry("search and selection", ["str"], "bool",
       "Returns whether every opening bracket of the kinds (), [] and {} is closed by the right kind in the right order; other characters are ignored, and an empty text gives True.")
def brackets_balanced(text):
    partner = {")": "(", "]": "[", "}": "{"}
    stack = []
    for char in text:
        if char in "([{":
            stack.append(char)
        elif char in partner:
            if not stack or stack.pop() != partner[char]:
                return False
    return not stack


@entry("search and selection", ["list[str]"], "int",
       "Returns the value of an expression of whole numbers in which the operators +, -, * and / follow their operands; / rounds down, and a division by zero or a wrong or empty expression gives 0.")
def evaluate_postfix(tokens):
    stack = []
    for token in tokens:
        if re.fullmatch(r"-?[0-9]+", token):
            stack.append(int(token))
        elif token in ("+", "-", "*", "/") and len(stack) >= 2:
            b, a = stack.pop(), stack.pop()
            if token == "+":
                stack.append(a + b)
            elif token == "-":
                stack.append(a - b)
            elif token == "*":
                stack.append(a * b)
            elif b == 0:
                return 0
            else:
                stack.append(a // b)
        else:
            return 0
    return stack[0] if len(stack) == 1 else 0


@entry("search and selection", ["list[str]"], "list[str]",
       "Returns the parts of an expression with +, -, *, / and round brackets rearranged so that operators follow their operands, with * and / before + and - and equal ones from left to right; every other part counts as an operand, and brackets without a partner are ignored.")
def infix_to_postfix(tokens):
    rank = {"+": 1, "-": 1, "*": 2, "/": 2}
    output, stack = [], []
    for token in tokens:
        if token in rank:
            while stack and rank.get(stack[-1], 0) >= rank[token]:
                output.append(stack.pop())
            stack.append(token)
        elif token == "(":
            stack.append(token)
        elif token == ")":
            while stack and stack[-1] != "(":
                output.append(stack.pop())
            if stack:
                stack.pop()
        else:
            output.append(token)
    return output + [token for token in reversed(stack) if token != "("]


@entry("search and selection", ["list[int]", "int"], "tuple[int,int]",
       "Returns the positions, smaller one first, of two different places whose items add up to a target; of several pairs the one that is complete first when reading from the left, and (-1, -1) if there is none.")
def two_sum(items, target):
    seen = {}
    for position, item in enumerate(items):
        if target - item in seen:
            return (seen[target - item], position)
        seen.setdefault(item, position)
    return (-1, -1)


@entry("search and selection", ["list[int]", "int"], "int",
       "Returns the largest sum of size neighbouring items; a size below 1 or above the length of the list gives 0.")
def max_window_sum(items, size):
    return max((sum(window) for window in sliding_windows(items, size)), default=0)


@entry("search and selection", ["list[int]", "int", "int"], "int",
       "Returns the sum of the items from position first to position last, both included, taken from the running totals, where total i is the sum of items 0 to i; a first position below 0 counts as 0 and a last position beyond the end as the last one, and the result is 0 if first is then after last.")
def range_sum_from_prefix(totals, first, last):
    first = max(first, 0)
    last = min(last, len(totals) - 1)
    if first > last:
        return 0
    return totals[last] - (totals[first - 1] if first > 0 else 0)


@entry("search and selection", ["str"], "int",
       "Returns the length of the longest connected piece of a text without a repeated character; an empty text gives 0.")
def longest_unique_substring(text):
    last_seen, start, best = {}, 0, 0
    for position, char in enumerate(text):
        start = max(start, last_seen.get(char, -1) + 1)
        last_seen[char] = position
        best = max(best, position - start + 1)
    return best


@entry("search and selection", ["list[int]"], "int",
       "Returns the value that fills more than half of a list; 0 if there is no such value.")
def majority_item(items):
    for value, count in Counter(items).most_common(1):
        if 2 * count > len(items):
            return value
    return 0


@entry("search and selection", ["list[int]"], "int",
       "Returns the smallest number from 0 to n that does not occur in a list of n numbers; repeats and numbers outside this range do no harm, and an empty list gives 0.")
def missing_number(items):
    present = set(items)
    return next(number for number in range(len(items) + 1) if number not in present)


@entry("search and selection", ["list[int]", "list[int]"], "list[int]",
       "Returns the values that occur in both of two sorted lists, each once and in rising order, found in one pass; unsorted lists are sorted first.")
def intersect_sorted(first, second):
    a, b = sorted(first), sorted(second)
    common, i, j = [], 0, 0
    while i < len(a) and j < len(b):
        if a[i] < b[j]:
            i += 1
        elif a[i] > b[j]:
            j += 1
        else:
            if not common or common[-1] != a[i]:
                common.append(a[i])
            i += 1
            j += 1
    return common


@entry("search and selection", ["list[tuple[int,int]]"], "list[tuple[int,int]]",
       "Returns the (start, end) ranges in rising order with all overlapping ones joined; ranges that share only an end point are joined too, and a range with its start after its end is turned around.")
def merge_intervals(intervals):
    merged = []
    for start, end in sorted((min(pair), max(pair)) for pair in intervals):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


@entry("search and selection", ["list[str]", "int"], "list[str]",
       "Returns the k values that occur most often, the most frequent first and equally frequent ones in order of first appearance; all values if there are fewer than k, and none if k is 0 or less.")
def top_k_frequent(items, k):
    return [value for value, count in Counter(items).most_common()[:max(k, 0)]]


@entry("search and selection", ["str", "int"], "int",
       "Returns a bucket number from 0 to size - 1, computed by multiplying by 31 and adding the code of each character in turn, and taking the remainder by size; an empty text or a size of 0 or less gives 0.")
def hash_text(text, size):
    if size <= 0:
        return 0
    bucket = 0
    for char in text:
        bucket = (bucket * 31 + ord(char)) % size
    return bucket


# ---------------------------------------------------------------------------
# PART "graphs"
# ---------------------------------------------------------------------------

@entry("graphs", ["list[tuple[str,str]]"], "list[str]",
       "Returns all nodes that occur in the edges of a graph, each once, in order of first appearance; no edges give an empty list.")
def graph_nodes(edges):
    return list(dict.fromkeys(node for edge in edges for node in edge))


@entry("graphs", ["list[tuple[str,str]]", "str"], "list[str]",
       "Returns the nodes that share an edge with a given node in an undirected graph, each once, in order of the edges; a node with an edge to itself is its own neighbour, and an unknown node gives an empty list.")
def node_neighbors(edges, node):
    return list(dict.fromkeys(b if a == node else a for a, b in edges if node in (a, b)))


@entry("graphs", ["list[tuple[str,str]]", "str", "str"], "bool",
       "Returns whether a directed graph has an edge from one node to another; the opposite direction does not count, and unknown nodes give False.")
def has_edge(edges, start, goal):
    return (start, goal) in edges


@entry("graphs", ["list[tuple[str,str]]", "str"], "int",
       "Returns how many edge ends touch a node in an undirected graph; repeated edges count each time, an edge from the node to itself counts twice, and an unknown node gives 0.")
def node_degree(edges, node):
    return sum((a == node) + (b == node) for a, b in edges)


@entry("graphs", ["list[tuple[str,str]]"], "list[tuple[str,int]]",
       "Returns for each node of a directed graph, in order of first appearance, the number of edges leading to it; repeated edges count each time.")
def in_degrees(edges):
    counts = dict.fromkeys(graph_nodes(edges), 0)
    for _, target in edges:
        counts[target] += 1
    return list(counts.items())


@entry("graphs", ["list[tuple[str,str]]"], "list[tuple[str,str]]",
       "Returns the directed graph with every edge turned around, in the same order; no edges give an empty list.")
def reverse_graph(edges):
    return [(b, a) for a, b in edges]


@entry("graphs", ["list[tuple[str,str]]"], "list[tuple[int,...]]",
       "Returns the grid with a 1 wherever a directed edge leads from the row node to the column node and 0 elsewhere, with the nodes in order of first appearance; no edges give an empty list.")
def adjacency_matrix(edges):
    nodes = graph_nodes(edges)
    known = set(edges)
    return [tuple(1 if (a, b) in known else 0 for b in nodes) for a in nodes]


@entry("graphs", ["list[tuple[str,str]]", "str"], "list[str]",
       "Returns the nodes reachable from a start along directed edges in order of their distance, equally distant ones in order of discovery; the start comes first and is included even if it is in no edge.")
def breadth_first_order(edges, start):
    order = [start]
    for node in order:
        for a, b in edges:
            if a == node and b not in order:
                order.append(b)
    return order


@entry("graphs", ["list[tuple[str,str]]", "str"], "list[str]",
       "Returns the nodes reachable from a start along directed edges, going as deep as possible first and trying edges in their order; the start comes first and is included even if it is in no edge.")
def depth_first_order(edges, start):
    order, stack = [], [start]
    while stack:
        node = stack.pop()
        if node not in order:
            order.append(node)
            stack.extend(b for a, b in reversed(edges) if a == node)
    return order


@entry("graphs", ["list[tuple[str,str]]", "str", "str"], "bool",
       "Returns whether a path of directed edges leads from one node to another; every node, even an unknown one, is reachable from itself.")
def is_reachable(edges, start, goal):
    return goal in breadth_first_order(edges, start)


@entry("graphs", ["list[tuple[str,str]]", "str", "str"], "list[str]",
       "Returns the nodes of a path with the fewest directed edges from start to goal, both included, the one found first if there are several; an empty list if there is no path, and only the start if both are the same.")
def shortest_path(edges, start, goal):
    paths = {start: [start]}
    queue = [start]
    for node in queue:
        for a, b in edges:
            if a == node and b not in paths:
                paths[b] = paths[node] + [b]
                queue.append(b)
    return paths.get(goal, [])


@entry("graphs", ["list[tuple[str,str]]", "str"], "list[tuple[str,int]]",
       "Returns for each node reachable from a start along directed edges the fewest steps to it, nearest first; the start has 0 and is included even if it is in no edge.")
def distances_from(edges, start):
    distances = {start: 0}
    queue = [start]
    for node in queue:
        for a, b in edges:
            if a == node and b not in distances:
                distances[b] = distances[node] + 1
                queue.append(b)
    return list(distances.items())


@entry("graphs", ["list[tuple[str,str]]"], "bool",
       "Returns whether every node of an undirected graph can be reached from every other; a graph without edges gives True.")
def is_connected(edges):
    nodes = graph_nodes(edges)
    if not nodes:
        return True
    both_ways = edges + reverse_graph(edges)
    return len(breadth_first_order(both_ways, nodes[0])) == len(nodes)


@entry("graphs", ["list[tuple[str,str]]"], "bool",
       "Returns whether a directed graph contains a path that returns to its start; an edge from a node to itself is such a path, and a graph without edges gives False.")
def has_cycle(edges):
    remaining = list(edges)
    while remaining:
        targets = {b for _, b in remaining}
        kept = [(a, b) for a, b in remaining if a in targets]
        if len(kept) == len(remaining):
            return True
        remaining = kept
    return False


@entry("graphs", ["list[tuple[str,str]]"], "bool",
       "Returns whether an undirected graph is connected and has no cycle; an edge listed several times, in either direction, counts once, an edge from a node to itself is a cycle, and a graph without edges gives True.")
def is_tree_graph(edges):
    if not edges:
        return True
    different = {frozenset(edge) for edge in edges}
    return is_connected(edges) and len(different) == len(graph_nodes(edges)) - 1


@entry("graphs", ["list[tuple[str,str]]"], "list[str]",
       "Returns the nodes of a directed graph ordered so that every edge leads forward, always taking the first-appearing node that is free; an empty list if a cycle makes this impossible or there are no edges.")
def topological_order(edges):
    waiting = dict(in_degrees(edges))
    order = []
    while waiting:
        free = [node for node, count in waiting.items() if count == 0]
        if not free:
            return []
        order.append(free[0])
        del waiting[free[0]]
        for a, b in edges:
            if a == free[0]:
                waiting[b] -= 1
    return order


@entry("graphs", ["list[tuple[str,str]]"], "bool",
       "Returns whether the nodes of an undirected graph can be split into two groups with edges only between the groups; an edge from a node to itself gives False, and a graph without edges gives True.")
def is_bipartite(edges):
    side = {}
    for start in graph_nodes(edges):
        if start in side:
            continue
        side[start] = 0
        queue = [start]
        for node in queue:
            for other in node_neighbors(edges, node):
                if other not in side:
                    side[other] = 1 - side[node]
                    queue.append(other)
                elif side[other] == side[node]:
                    return False
    return True


@entry("graphs", ["list[tuple[str,str,int]]", "str"], "list[tuple[str,int]]",
       "Returns for each node reachable from a start along directed edges (from, to, weight) the smallest total weight, in the order in which the nodes are settled: each time the waiting node with the smallest total weight, and the first by name if several have it; negative weights count as 0, and the start has 0 and is always included.")
def dijkstra_distances(edges, start):
    done = {}
    heap = [(0, start)]
    while heap:
        distance, node = heapq.heappop(heap)
        if node in done:
            continue
        done[node] = distance
        for a, b, weight in edges:
            if a == node and b not in done:
                heapq.heappush(heap, (distance + max(weight, 0), b))
    return list(done.items())


@entry("graphs", ["list[tuple[str,str]]", "str", "str"], "list[str]",
       "Returns the path from start to goal read back from pairs (node, previous node); the first pair of a node counts, and the result is an empty list if the pairs do not lead back to the start.")
def path_from_predecessors(previous, start, goal):
    links = dict(reversed(previous))
    path = [goal]
    while path[-1] != start:
        before = links.get(path[-1])
        if before is None or before in path:
            return []
        path.append(before)
    return path[::-1]


@entry("graphs", ["list[tuple[str,str,int]]", "list[str]"], "int",
       "Returns the sum of the weights along a path of nodes in a directed graph of edges (from, to, weight); of repeated edges the first counts, a path with fewer than two nodes gives 0, and a missing edge gives -1.")
def path_weight(edges, path):
    weights = {(a, b): weight for a, b, weight in reversed(edges)}
    steps = list(zip(path, path[1:]))
    if any(step not in weights for step in steps):
        return -1
    return sum(weights[step] for step in steps)


@entry("graphs", ["list[tuple[str,str,int]]"], "list[tuple[str,str,int]]",
       "Returns the edges (node, node, weight) of least total weight that link all nodes of an undirected graph, lightest first and equal weights in their given order; if the graph is not connected, each connected part is linked by itself.")
def minimum_spanning_tree(edges):
    group = {node: node for node in graph_nodes([(a, b) for a, b, _ in edges])}
    chosen = []
    for a, b, weight in sorted(edges, key=lambda edge: edge[2]):
        kept, joined = group[a], group[b]
        if kept != joined:
            chosen.append((a, b, weight))
            for node in group:
                if group[node] == joined:
                    group[node] = kept
    return chosen


@entry("graphs", ["list[tuple[str,str]]", "str"], "str",
       "Returns the representative of a node's group, found by following pairs (node, parent) until a node is its own parent or has no pair; the first pair of a node counts, and links in a circle are followed only until a node would repeat.")
def find_set_root(parents, node):
    links = dict(reversed(parents))
    seen = {node}
    while links.get(node, node) not in seen:
        node = links[node]
        seen.add(node)
    return node


@entry("graphs", ["list[tuple[str,str]]", "str", "str"], "list[tuple[str,str]]",
       "Returns the pairs (node, parent) after joining the groups of two nodes by placing the representative of the second under that of the first; unknown nodes are added as their own groups first, and of repeated nodes only the first pair is kept.")
def union_sets(parents, first, second):
    links = {}
    for node, parent in parents + [(first, first), (second, second)]:
        links.setdefault(node, parent)
    first_root = find_set_root(parents, first)
    second_root = find_set_root(parents, second)
    if first_root != second_root:
        links[second_root] = first_root
    return list(links.items())


@entry("graphs", ["list[tuple[int,...]]", "tuple[int,int]", "int"], "list[tuple[int,...]]",
       "Returns the grid with the area of equal cells around a position (row, column), connected up, down, left and right, given a new value; a position outside the grid gives an unchanged copy.")
def flood_fill(grid, position, value):
    cells = [list(row) for row in grid]
    row, column = position
    if is_in_grid(grid, row, column) and grid[row][column] != value:
        old = grid[row][column]
        cells[row][column] = value
        queue = [(row, column)]
        for r, c in queue:
            for near_row, near_column in neighbor_positions(grid, r, c):
                if cells[near_row][near_column] == old:
                    cells[near_row][near_column] = value
                    queue.append((near_row, near_column))
    return [tuple(cells_row) for cells_row in cells]


@entry("graphs", ["list[tuple[int,...]]"], "int",
       "Returns how many separate areas of cells with the value 1, connected up, down, left and right, a grid contains; all other values are water, and a grid without cells gives 0.")
def count_islands(grid):
    seen, count = set(), 0
    for r, row in enumerate(grid):
        for c, value in enumerate(row):
            if value != 1 or (r, c) in seen:
                continue
            count += 1
            seen.add((r, c))
            queue = [(r, c)]
            for here_row, here_column in queue:
                for near in neighbor_positions(grid, here_row, here_column):
                    if grid[near[0]][near[1]] == 1 and near not in seen:
                        seen.add(near)
                        queue.append(near)
    return count


@entry("graphs", ["list[tuple[int,...]]", "tuple[int,int]", "tuple[int,int]"], "int",
       "Returns the fewest steps up, down, left or right between two cells (row, column) through open cells, which have the value 0; -1 if there is no way or if the start or goal is blocked or outside the grid.")
def grid_shortest_path(grid, start, goal):
    for row, column in (start, goal):
        if not is_in_grid(grid, row, column) or grid[row][column] != 0:
            return -1
    steps = {start: 0}
    queue = [start]
    for here in queue:
        if here == goal:
            return steps[here]
        for near in neighbor_positions(grid, here[0], here[1]):
            if grid[near[0]][near[1]] == 0 and near not in steps:
                steps[near] = steps[here] + 1
                queue.append(near)
    return -1


# ---------------------------------------------------------------------------
# PART "recursion and dynamic programming"
# ---------------------------------------------------------------------------

@entry("recursion and dynamic programming", ["list[int]", "int"], "list[tuple[int,...]]",
       "Returns every selection of size items, chosen by position and kept in list order; only the first 10 items are used, size 0 gives one empty selection, and a negative or too large size gives an empty list.")
def combinations(items, size):
    if size < 0:
        return []
    return list(itertools.combinations(items[:10], size))


@entry("recursion and dynamic programming", ["list[int]"], "list[tuple[int,...]]",
       "Returns every order in which the items can be arranged, treating equal items as different; only the first 6 items are used, and an empty list gives one empty arrangement.")
def permutations(items):
    return list(itertools.permutations(items[:6]))


@entry("recursion and dynamic programming", ["int"], "list[str]",
       "Returns all texts of n characters made of zeros and ones in rising order; n of 0 or less gives only the empty text, and n above 10 counts as 10.")
def binary_strings(n):
    texts = [""]
    for _ in range(min(n, 10)):
        texts = [text + digit for text in texts for digit in "01"]
    return texts


@entry("recursion and dynamic programming", ["int", "tuple[str,str,str]"], "list[tuple[str,str]]",
       "Returns the moves (from, to) that bring n discs from the first peg to the second using the third, never placing a larger disc on a smaller one; n of 0 or less gives no moves, and n above 8 counts as 8.")
def hanoi_moves(n, pegs):
    if n <= 0:
        return []
    n = min(n, 8)
    source, target, spare = pegs
    before = hanoi_moves(n - 1, (source, spare, target))
    after = hanoi_moves(n - 1, (spare, target, source))
    return before + [(source, target)] + after


@entry("recursion and dynamic programming", ["list[int]", "int"], "int",
       "Returns the fewest coins that make up an amount when each coin value may be used any number of times; coin values of 0 or less are ignored, the amount 0 needs 0 coins, and an amount that cannot be made gives -1.")
def min_coins(coins, amount):
    if amount < 0:
        return -1
    impossible = amount + 1
    fewest = [0] + [impossible] * amount
    for coin in {coin for coin in coins if coin > 0}:
        for total in range(coin, amount + 1):
            if fewest[total - coin] + 1 < fewest[total]:
                fewest[total] = fewest[total - coin] + 1
    return fewest[amount] if fewest[amount] < impossible else -1


@entry("recursion and dynamic programming", ["list[int]", "int"], "int",
       "Returns how many different selections of coins make up an amount, order not mattering, when each value may be used any number of times; repeated values count once, values of 0 or less are ignored, the amount 0 gives 1 and a negative amount 0.")
def count_coin_ways(coins, amount):
    if amount < 0:
        return 0
    ways = [1] + [0] * amount
    for coin in {coin for coin in coins if coin > 0}:
        for total in range(coin, amount + 1):
            ways[total] += ways[total - coin]
    return ways[amount]


@entry("recursion and dynamic programming", ["list[int]", "int"], "bool",
       "Returns whether some of the items add up to a target, using each at most once; items may be negative, and the target 0 can always be made by choosing nothing.")
def can_make_sum(items, target):
    # Bit number (sum + offset) of the whole number "reachable" marks a sum that can be made.
    offset = -sum(item for item in items if item < 0)
    reachable = 1 << offset
    for item in items:
        reachable |= reachable << item if item >= 0 else reachable >> -item
    position = target + offset
    return position >= 0 and (reachable >> position) & 1 == 1


@entry("recursion and dynamic programming", ["list[tuple[int,int]]", "int"], "int",
       "Returns the greatest total value of items (weight, value), each used at most once, whose weights together do not exceed a limit; items with negative weight are ignored, and a negative limit or no useful item gives 0.")
def knapsack_value(items, limit):
    if limit < 0:
        return 0
    best = [0] * (limit + 1)
    for weight, value in items:
        if 0 <= weight <= limit and value > 0:
            best = best[:weight] + [
                without if without > rest + value else rest + value
                for without, rest in zip(best[weight:], best)
            ]
    return best[limit]


@entry("recursion and dynamic programming", ["str", "str"], "str",
       "Returns a longest text whose characters occur in both texts in the same order, not necessarily side by side; of several equally long ones always the same is chosen, and nothing in common gives an empty text.")
def longest_common_subsequence(first, second):
    row = [""] * (len(second) + 1)
    for a in first:
        new = [""]
        for j, b in enumerate(second):
            new.append(row[j] + a if a == b else max(row[j + 1], new[j], key=len))
        row = new
    return row[-1]


@entry("recursion and dynamic programming", ["str", "str"], "int",
       "Returns the fewest insertions, deletions and replacements of single characters that turn one text into another; if one text is empty this is the length of the other.")
def edit_distance(first, second):
    row = list(range(len(second) + 1))
    for i, a in enumerate(first, 1):
        new = [i]
        for j, b in enumerate(second, 1):
            new.append(min(row[j] + 1, new[j - 1] + 1, row[j - 1] + (a != b)))
        row = new
    return row[-1]


@entry("recursion and dynamic programming", ["list[int]"], "int",
       "Returns the length of the longest selection of items, kept in their order, in which each is greater than the one before; an empty list gives 0.")
def longest_increasing_subsequence(items):
    smallest_ends = []
    for item in items:
        position = bisect_left(smallest_ends, item)
        smallest_ends[position:position + 1] = [item]
    return len(smallest_ends)


@entry("recursion and dynamic programming", ["int", "int"], "int",
       "Returns how many ways lead from the top left to the bottom right cell of a grid with the given numbers of rows and columns going only right or down; 0 if either number is 0 or less.")
def grid_path_count(rows, columns):
    if rows <= 0 or columns <= 0:
        return 0
    return math.comb(rows + columns - 2, rows - 1)


@entry("recursion and dynamic programming", ["list[tuple[int,...]]"], "int",
       "Returns the smallest sum of cells on a way from top left to bottom right going only right or down, both corners included; a grid without cells gives 0.")
def min_path_sum(grid):
    if not grid or not grid[0]:
        return 0
    best = list(itertools.accumulate(grid[0]))
    for row in grid[1:]:
        new = [best[0] + row[0]]
        for c in range(1, len(row)):
            new.append(row[c] + min(best[c], new[c - 1]))
        best = new
    return best[-1]


@entry("recursion and dynamic programming", ["list[int]"], "int",
       "Returns the largest sum of items of which no two are neighbours in the list; choosing nothing is allowed, so an empty list or one without positive items gives 0.")
def max_nonadjacent_sum(items):
    before, best = 0, 0
    for item in items:
        before, best = best, max(best, before + item)
    return best


@entry("recursion and dynamic programming", ["list[tuple[int,int]]"], "list[tuple[int,int]]",
       "Returns a largest selection of time ranges (start, end) that do not overlap, always taking the one that ends first; a range may start when another ends, and ranges with their start after their end are ignored.")
def select_activities(activities):
    chosen = []
    valid = [(start, end) for start, end in activities if start <= end]
    for start, end in sorted(valid, key=lambda activity: (activity[1], activity[0])):
        if not chosen or start >= chosen[-1][1]:
            chosen.append((start, end))
    return chosen


@entry("recursion and dynamic programming", ["list[tuple[float,float]]", "float"], "float",
       "Returns the greatest value that fits a weight limit when items (weight, value) may be divided; negative weights and a negative limit count as 0, items without positive value are ignored, and no items give 0.0.")
def fractional_knapsack(items, limit):
    room, total = max(limit, 0.0), 0.0
    useful = [(max(weight, 0.0), value) for weight, value in items if value > 0]
    useful.sort(key=lambda item: item[1] / item[0] if item[0] > 0 else math.inf, reverse=True)
    for weight, value in useful:
        if weight > room:
            return float(total + value * room / weight)
        total += value
        room -= weight
    return float(total)


@entry("recursion and dynamic programming", ["list[tuple[str,int]]"], "list[tuple[str,str]]",
       "Returns for each character of pairs (character, count) a Huffman code of zeros and ones, shorter for frequent characters, by repeatedly joining the two rarest groups, the rarer getting 0 and on a tie the older one; the first pair of a character counts, negative counts are 0, and a single character gets the code 0.")
def huffman_codes(counts):
    amounts = {}
    for char, count in counts:
        amounts.setdefault(char, max(count, 0))
    if len(amounts) == 1:
        return [(char, "0") for char in amounts]
    codes = dict.fromkeys(amounts, "")
    heap = [(count, i, [char]) for i, (char, count) in enumerate(amounts.items())]
    heapq.heapify(heap)
    number = len(heap)
    while len(heap) > 1:
        low, high = heapq.heappop(heap), heapq.heappop(heap)
        for digit, group in (("0", low[2]), ("1", high[2])):
            for char in group:
                codes[char] = digit + codes[char]
        heapq.heappush(heap, (low[0] + high[0], number, low[2] + high[2]))
        number += 1
    return list(codes.items())


@entry("recursion and dynamic programming", ["list[int]", "int"], "bool",
       "Returns whether a queen in the next row at a given column is not attacked along a column or diagonal by the queens placed so far, given as the column of the queen in each row; without queens it is True, and the size of the board is not checked.")
def queen_is_safe(queens, column):
    row = len(queens)
    return all(
        other != column and abs(other - column) != row - r
        for r, other in enumerate(queens)
    )


# ---------------------------------------------------------------------------
# One worked example for every function: (list of arguments, result)
# ---------------------------------------------------------------------------

EXAMPLES = {
    # counting, bits and polynomials
    "binomial_coefficient": ([5, 2], 10),
    "count_arrangements": ([5, 2], 20),
    "pascal_row": ([4], [1, 4, 6, 4, 1]),
    "count_one_bits": ([13], 3),
    "get_bit": ([10, 1], 1),
    "set_bit": ([8, 1], 10),
    "clear_bit": ([10, 3], 2),
    "toggle_bit": ([5, 1], 7),
    "is_power_of_two": ([16], True),
    "evaluate_polynomial": ([[1.0, 2.0, 3.0], 2.0], 17.0),
    "add_polynomials": ([[1.0, 2.0], [3.0, 4.0, 5.0]], [4.0, 6.0, 5.0]),
    "multiply_polynomials": ([[1.0, 2.0], [3.0, 4.0]], [3.0, 10.0, 8.0]),
    "solve_quadratic": ([1.0, -3.0, 2.0], [1.0, 2.0]),
    # grids
    "sliding_windows": ([[1, 2, 3, 4], 2], [(1, 2), (2, 3), (3, 4)]),
    "row_sums": ([[(1, 2), (3, 4)]], [3, 7]),
    "make_grid": ([2, 3, 7], [(7, 7, 7), (7, 7, 7)]),
    "grid_size": ([[(1, 2, 3), (4, 5, 6)]], (2, 3)),
    "get_cell": ([[(1, 2), (3, 4)], 1, 0], 3),
    "set_cell": ([[(1, 2), (3, 4)], (0, 1), 9], [(1, 9), (3, 4)]),
    "get_column": ([[(1, 2), (3, 4)], 1], [2, 4]),
    "column_sums": ([[(1, 2), (3, 4)]], [4, 6]),
    "grid_total": ([[(1, 2), (3, 4)]], 10),
    "is_in_grid": ([[(1, 2), (3, 4)], 2, 0], False),
    "find_in_grid": ([[(1, 2), (3, 4)], 3], (1, 0)),
    "neighbor_positions": ([[(1, 2, 3), (4, 5, 6)], 0, 1], [(1, 1), (0, 0), (0, 2)]),
    "count_neighbors": ([[(1, 0, 1), (0, 1, 0), (1, 0, 0)], 1, 1], 3),
    "main_diagonal": ([[(1, 2, 3), (4, 5, 6), (7, 8, 9)]], [1, 5, 9]),
    "transpose": ([[(1, 2, 3), (4, 5, 6)]], [(1, 4), (2, 5), (3, 6)]),
    "rotate_grid": ([[(1, 2, 3), (4, 5, 6)]], [(4, 1), (5, 2), (6, 3)]),
    "mirror_grid": ([[(1, 2, 3), (4, 5, 6)]], [(3, 2, 1), (6, 5, 4)]),
    "is_square_grid": ([[(1, 2, 3), (4, 5, 6)]], False),
    "is_symmetric_matrix": ([[(1, 2), (2, 5)]], True),
    "identity_matrix": ([3], [(1, 0, 0), (0, 1, 0), (0, 0, 1)]),
    "add_matrices": ([[(1, 2), (3, 4)], [(10, 20), (30, 40)]], [(11, 22), (33, 44)]),
    "scale_matrix": ([[(1, 2), (3, 4)], 3], [(3, 6), (9, 12)]),
    "multiply_matrix_vector": ([[(1, 2), (3, 4)], [5, 6]], [17, 39]),
    "multiply_matrices": ([[(1, 2), (3, 4)], [(5, 6), (7, 8)]], [(19, 22), (43, 50)]),
    "multiplication_table": ([3], [(1, 2, 3), (2, 4, 6), (3, 6, 9)]),
    # search and selection
    "binary_search": ([[1, 3, 5, 7, 9], 7], 3),
    "lower_bound": ([[1, 3, 3, 5], 3], 1),
    "upper_bound": ([[1, 3, 3, 5], 3], 3),
    "closest_value": ([[1, 4, 9], 6], 4),
    "kth_smallest": ([[7, 2, 9, 4], 2], 4),
    "insert_sorted": ([[1, 3, 5], 4], [1, 3, 4, 5]),
    "merge_sorted": ([[1, 4, 6], [2, 4]], [1, 2, 4, 4, 6]),
    "partition_by_pivot": ([[5, 1, 4, 9, 4], 4], ([1], [4, 4], [5, 9])),
    "heap_push": ([[1, 3, 8, 5], 2], [1, 2, 8, 5, 3]),
    "heap_pop": ([[1, 2, 8, 5, 3]], (1, [2, 3, 8, 5])),
    "build_heap": ([[5, 3, 8, 1]], [1, 3, 8, 5]),
    "is_heap": ([[1, 3, 2, 5]], True),
    "brackets_balanced": (["a(b[c]{d})"], True),
    "evaluate_postfix": ([["2", "3", "4", "*", "+"]], 14),
    "infix_to_postfix": ([["(", "2", "+", "3", ")", "*", "4"]], ["2", "3", "+", "4", "*"]),
    "two_sum": ([[3, 8, 5, 2], 7], (2, 3)),
    "max_window_sum": ([[2, 9, 1, 7], 2], 11),
    "range_sum_from_prefix": ([[3, 4, 8, 9, 14], 1, 3], 6),
    "longest_unique_substring": (["abcabcbb"], 3),
    "majority_item": ([[2, 1, 2, 2, 3]], 2),
    "missing_number": ([[3, 0, 1]], 2),
    "intersect_sorted": ([[1, 2, 4, 6], [2, 3, 6]], [2, 6]),
    "merge_intervals": ([[(1, 3), (8, 9), (2, 5)]], [(1, 5), (8, 9)]),
    "top_k_frequent": ([["b", "a", "c", "a", "c", "a"], 2], ["a", "c"]),
    "hash_text": (["ab", 10], 5),
    # graphs
    "graph_nodes": ([[("A", "B"), ("B", "C")]], ["A", "B", "C"]),
    "node_neighbors": ([[("A", "B"), ("C", "A"), ("B", "C")], "A"], ["B", "C"]),
    "has_edge": ([[("A", "B"), ("B", "C")], "B", "A"], False),
    "node_degree": ([[("A", "B"), ("C", "A"), ("B", "C")], "A"], 2),
    "in_degrees": ([[("A", "B"), ("A", "C"), ("B", "C")]], [("A", 0), ("B", 1), ("C", 2)]),
    "reverse_graph": ([[("A", "B"), ("B", "C")]], [("B", "A"), ("C", "B")]),
    "adjacency_matrix": ([[("A", "B"), ("B", "C")]], [(0, 1, 0), (0, 0, 1), (0, 0, 0)]),
    "breadth_first_order": ([[("A", "B"), ("A", "C"), ("B", "D")], "A"], ["A", "B", "C", "D"]),
    "depth_first_order": ([[("A", "B"), ("A", "C"), ("B", "D")], "A"], ["A", "B", "D", "C"]),
    "is_reachable": ([[("A", "B"), ("B", "C")], "A", "C"], True),
    "shortest_path": (
        [[("A", "B"), ("B", "C"), ("C", "D"), ("A", "C")], "A", "D"],
        ["A", "C", "D"],
    ),
    "distances_from": (
        [[("A", "B"), ("A", "C"), ("B", "D")], "A"],
        [("A", 0), ("B", 1), ("C", 1), ("D", 2)],
    ),
    "is_connected": ([[("A", "B"), ("C", "D")]], False),
    "has_cycle": ([[("A", "B"), ("B", "C"), ("C", "A")]], True),
    "is_tree_graph": ([[("A", "B"), ("A", "C"), ("C", "D")]], True),
    "topological_order": ([[("B", "C"), ("A", "B"), ("A", "C")]], ["A", "B", "C"]),
    "is_bipartite": ([[("A", "B"), ("B", "C"), ("C", "A")]], False),
    "dijkstra_distances": (
        [[("A", "B", 1), ("A", "C", 5), ("B", "C", 2)], "A"],
        [("A", 0), ("B", 1), ("C", 3)],
    ),
    "path_from_predecessors": ([[("B", "A"), ("C", "B")], "A", "C"], ["A", "B", "C"]),
    "path_weight": ([[("A", "B", 4), ("B", "C", 3)], ["A", "B", "C"]], 7),
    "minimum_spanning_tree": (
        [[("A", "C", 3), ("A", "B", 1), ("B", "C", 2)]],
        [("A", "B", 1), ("B", "C", 2)],
    ),
    "find_set_root": ([[("a", "a"), ("b", "a"), ("c", "b")], "c"], "a"),
    "union_sets": (
        [[("a", "a"), ("b", "b"), ("c", "b")], "a", "c"],
        [("a", "a"), ("b", "a"), ("c", "b")],
    ),
    "flood_fill": (
        [[(1, 1, 0), (0, 1, 0), (1, 0, 1)], (0, 0), 5],
        [(5, 5, 0), (0, 5, 0), (1, 0, 1)],
    ),
    "count_islands": ([[(1, 1, 0), (0, 0, 0), (0, 1, 1)]], 2),
    "grid_shortest_path": ([[(0, 1, 0), (0, 1, 0), (0, 0, 0)], (0, 0), (0, 2)], 6),
    # recursion and dynamic programming
    "combinations": ([[1, 2, 3], 2], [(1, 2), (1, 3), (2, 3)]),
    "permutations": (
        [[1, 2, 3]],
        [(1, 2, 3), (1, 3, 2), (2, 1, 3), (2, 3, 1), (3, 1, 2), (3, 2, 1)],
    ),
    "binary_strings": ([2], ["00", "01", "10", "11"]),
    "hanoi_moves": ([2, ("A", "C", "B")], [("A", "B"), ("A", "C"), ("B", "C")]),
    "min_coins": ([[1, 3, 4], 6], 2),
    "count_coin_ways": ([[1, 2, 5], 5], 4),
    "can_make_sum": ([[3, 34, 4, 12, 5, 2], 9], True),
    "knapsack_value": ([[(2, 3), (3, 4), (4, 5)], 5], 7),
    "longest_common_subsequence": (["banana", "atana"], "aana"),
    "edit_distance": (["kitten", "sitting"], 3),
    "longest_increasing_subsequence": ([[10, 9, 2, 5, 3, 7, 101, 18]], 4),
    "grid_path_count": ([3, 3], 6),
    "min_path_sum": ([[(1, 3, 1), (1, 5, 1), (4, 2, 1)]], 7),
    "max_nonadjacent_sum": ([[2, 7, 9, 3, 1]], 12),
    "select_activities": ([[(1, 4), (3, 5), (5, 7), (6, 8)]], [(1, 4), (5, 7)]),
    "fractional_knapsack": ([[(10.0, 60.0), (20.0, 100.0), (30.0, 120.0)], 50.0], 240.0),
    "huffman_codes": ([[("a", 5), ("b", 2), ("c", 1)]], [("a", "1"), ("b", "01"), ("c", "00")]),
    "queen_is_safe": ([[1, 3], 0], True),
}
