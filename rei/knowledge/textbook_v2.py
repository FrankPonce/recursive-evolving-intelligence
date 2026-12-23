import math
from itertools import combinations, zip_longest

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
# Part 1: text
# ---------------------------------------------------------------------------

@entry("text", ["str"], "list[str]",
       "Returns the words of the text, split at any whitespace; text without words gives an empty list.")
def split_words(text):
    return text.split()


@entry("text", ["list[str]", "str"], "str",
       "Returns all the pieces joined into one text with the separator between them; an empty list gives empty text.")
def join_with(pieces, separator):
    return separator.join(pieces)


@entry("text", ["str", "str", "str"], "str",
       "Returns the text with every occurrence of old replaced by new; if old is empty the text is returned unchanged.")
def replace_all(text, old, new):
    if old == "":
        return text
    return text.replace(old, new)


@entry("text", ["str"], "str",
       "Returns the text with all letters in lower case; other characters stay as they are.")
def to_lower(text):
    return text.lower()


@entry("text", ["str"], "str",
       "Returns the text with all letters in upper case; other characters stay as they are.")
def to_upper(text):
    return text.upper()


@entry("text", ["str"], "str",
       "Returns the text without whitespace at its start and end; text of only whitespace gives empty text.")
def strip_spaces(text):
    return text.strip()


@entry("text", ["str", "str"], "int",
       "Returns the position (from 0) where part first occurs in the text, or -1 if it does not occur; an empty part gives 0.")
def find_first(text, part):
    return text.find(part)


@entry("text", ["str", "str"], "list[str]",
       "Returns the pieces of the text between occurrences of the separator, keeping empty pieces; an empty separator gives the whole text as one piece.")
def split_on(text, separator):
    if separator == "":
        return [text]
    return text.split(separator)


@entry("text", ["str", "str"], "int",
       "Returns how many times part occurs in the text without overlapping; an empty part gives 0.")
def count_occurrences(text, part):
    if part == "":
        return 0
    return text.count(part)


@entry("text", ["str"], "str",
       "Returns the characters of the text in reverse order; empty text stays empty.")
def reverse_text(text):
    return text[::-1]


@entry("text", ["str", "int"], "str",
       "Returns the first count characters of the text, or all of it if it is shorter; a count of zero or less gives empty text.")
def first_characters(text, count):
    return text[:max(count, 0)]


@entry("text", ["str", "int"], "str",
       "Returns the text with spaces added on the left until it has the given width; text that is already long enough is unchanged.")
def pad_left(text, width):
    return " " * (width - len(text)) + text


@entry("text", ["str"], "str",
       "Returns the words joined by single spaces, each with its first letter in upper case and the rest in lower case; text without words gives empty text.")
def capitalize_words(text):
    return " ".join(word.capitalize() for word in text.split())


@entry("text", ["str", "str"], "str",
       "Returns the text without the given prefix, removed once; text that does not start with the prefix is unchanged.")
def remove_prefix(text, prefix):
    return text.removeprefix(prefix)


@entry("text", ["str"], "list[str]",
       "Returns the lines of the text without their line breaks; empty text gives an empty list, and a final line break adds no extra line.")
def split_lines(text):
    return text.splitlines()


@entry("text", ["str"], "int",
       "Returns the number of words separated by whitespace in the text; text without words gives 0.")
def count_words(text):
    return len(text.split())


@entry("text", ["str", "int"], "str",
       "Returns the text centered in the given width using spaces, with any odd extra space on the right; text that is already long enough is unchanged.")
def center_text(text, width):
    missing = max(width - len(text), 0)
    left = missing // 2
    return " " * left + text + " " * (missing - left)


@entry("text", ["str", "int"], "str",
       "Returns the text repeated count times in a row; a count of zero or less gives empty text.")
def repeat_text(text, count):
    return text * count


@entry("text", ["str"], "str",
       "Returns only the letters, digits and whitespace of the text, dropping punctuation and other symbols; empty text stays empty.")
def remove_punctuation(text):
    return "".join(char for char in text if char.isalnum() or char.isspace())


@entry("text", ["str"], "str",
       "Returns the longest word separated by whitespace, the first one if several are equally long; text without words gives empty text.")
def longest_word(text):
    return max(text.split(), key=len, default="")


@entry("text", ["str", "str"], "str",
       "Returns the text without the given suffix, removed once; text that does not end with the suffix is unchanged.")
def remove_suffix(text, suffix):
    return text.removesuffix(suffix)


@entry("text", ["str"], "int",
       "Returns how many characters are one of the vowels a, e, i, o, u in upper or lower case; empty text gives 0.")
def count_vowels(text):
    return sum(1 for char in text if char in "aeiouAEIOU")


@entry("text", ["str", "int"], "str",
       "Returns the text cut to at most limit characters, ending in three dots if it was cut; a limit under 3 leaves only that many dots, and a negative limit counts as 0.")
def shorten_text(text, limit):
    if len(text) <= limit:
        return text
    if limit <= 3:
        return "." * limit
    return text[:limit - 3] + "..."


@entry("text", ["str"], "str",
       "Returns only the digits 0 to 9 found in the text, in their original order; text without digits gives empty text.")
def extract_digits(text):
    return "".join(char for char in text if char in "0123456789")


@entry("text", ["str"], "str",
       "Returns the text with each stretch of whitespace turned into one space and none at the ends; text of only whitespace gives empty text.")
def collapse_spaces(text):
    return " ".join(text.split())


# ---------------------------------------------------------------------------
# Part 2: numbers
# ---------------------------------------------------------------------------

@entry("numbers", ["list[float]"], "float",
       "Returns the average (sum divided by count) of the numbers; an empty list gives 0.0.")
def average(numbers):
    if not numbers:
        return 0.0
    return float(sum(numbers) / len(numbers))


@entry("numbers", ["float", "int"], "float",
       "Returns the number rounded to the given count of decimal places; exact halves go to the even digit, and negative places round to tens, hundreds and so on.")
def round_to_places(number, places):
    return float(round(number, places))


@entry("numbers", ["float"], "int",
       "Returns the nearest whole number; exact halves always go up, so 2.5 gives 3 and -2.5 gives -2.")
def round_half_up(number):
    whole = math.floor(number)
    if number - whole >= 0.5:
        return whole + 1
    return whole


@entry("numbers", ["int", "int", "int"], "int",
       "Returns the number limited to the range from low to high, both included; if low is greater than high the two limits are swapped.")
def clamp(number, low, high):
    if low > high:
        low, high = high, low
    return max(low, min(number, high))


@entry("numbers", ["int", "int"], "float",
       "Returns what percentage part is of whole, so 1 of 4 gives 25.0; a whole of zero gives 0.0.")
def percentage_of(part, whole):
    if whole == 0:
        return 0.0
    return 100 * part / whole


@entry("numbers", ["int", "int"], "tuple[int,int]",
       "Returns the quotient rounded down and the remainder of dividing number by divisor; a divisor of zero gives 0 and the number itself.")
def quotient_and_remainder(number, divisor):
    if divisor == 0:
        return (0, number)
    return divmod(number, divisor)


@entry("numbers", ["int", "int"], "int",
       "Returns base multiplied by itself exponent times; an exponent of zero gives 1 and a negative exponent gives 0.")
def power(base, exponent):
    if exponent < 0:
        return 0
    return base ** exponent


@entry("numbers", ["int"], "list[int]",
       "Returns all positive divisors of the number in increasing order, ignoring its sign; zero gives an empty list.")
def list_divisors(number):
    size = abs(number)
    small = [d for d in range(1, math.isqrt(size) + 1) if size % d == 0]
    large = [size // d for d in reversed(small) if d * d != size]
    return small + large


@entry("numbers", ["int"], "int",
       "Returns the factorial, the product of all whole numbers from 1 to the number; zero and negative numbers give 1.")
def factorial(number):
    return math.factorial(max(number, 0))


@entry("numbers", ["int"], "int",
       "Returns how many decimal digits the number has, not counting a minus sign; zero has 1 digit.")
def count_digits(number):
    return len(str(abs(number)))


@entry("numbers", ["int"], "str",
       "Returns the number written in binary with the digits 0 and 1; zero gives \"0\" and negative numbers start with a minus sign.")
def to_binary(number):
    return format(number, "b")


@entry("numbers", ["str"], "int",
       "Returns the number that a text of binary digits stands for; empty text or text with anything other than 0 and 1 gives 0.")
def from_binary(text):
    if text == "" or any(char not in "01" for char in text):
        return 0
    return int(text, 2)


@entry("numbers", ["float"], "float",
       "Returns the temperature in degrees Fahrenheit for one given in degrees Celsius, without rounding; 0.0 gives 32.0.")
def celsius_to_fahrenheit(celsius):
    return float(celsius * 9 / 5 + 32)


@entry("numbers", ["int", "int"], "int",
       "Returns the smallest positive number that both numbers divide evenly, ignoring signs; if either number is zero the result is 0.")
def least_common_multiple(first, second):
    return math.lcm(first, second)


@entry("numbers", ["int"], "int",
       "Returns the square root of the number rounded down to a whole number; negative numbers give 0.")
def whole_square_root(number):
    return math.isqrt(max(number, 0))


@entry("numbers", ["list[float]"], "float",
       "Returns the population standard deviation, a measure of how far the numbers typically lie from their average; an empty list gives 0.0.")
def standard_deviation(numbers):
    if not numbers:
        return 0.0
    center = sum(numbers) / len(numbers)
    return math.sqrt(sum((x - center) ** 2 for x in numbers) / len(numbers))


@entry("numbers", ["int"], "list[int]",
       "Returns the prime factors of the number in increasing order, repeated as often as they divide it; numbers below 2 give an empty list.")
def prime_factors(number):
    factors = []
    divisor = 2
    while divisor * divisor <= number:
        while number % divisor == 0:
            factors.append(divisor)
            number //= divisor
        divisor += 1
    if number > 1:
        factors.append(number)
    return factors


@entry("numbers", ["float", "float"], "float",
       "Returns the percentage by which a value changed from old to new, measured against the size of old; an old value of zero gives 0.0.")
def percent_change(old, new):
    if old == 0:
        return 0.0
    return float((new - old) / abs(old) * 100)


@entry("numbers", ["float"], "int",
       "Returns the whole part of the number by dropping its decimals, moving toward zero, so -2.7 gives -2.")
def drop_decimals(number):
    return math.trunc(number)


@entry("numbers", ["int", "int"], "int",
       "Returns the multiple of step nearest to the number; exact halves go up, the sign of step is ignored, and a step of zero gives the number itself.")
def round_to_multiple(number, step):
    if step == 0:
        return number
    step = abs(step)
    return (2 * number + step) // (2 * step) * step


@entry("numbers", ["int", "int"], "int",
       "Returns number divided by divisor, rounded up to a whole number; a divisor of zero gives 0.")
def divide_rounding_up(number, divisor):
    if divisor == 0:
        return 0
    return -(-number // divisor)


@entry("numbers", ["int"], "int",
       "Returns the Fibonacci number at the given position, where positions 0 and 1 hold 0 and 1 and each later one is the sum of the two before; negative positions give 0.")
def fibonacci(position):
    current, following = 0, 1
    for _ in range(position):
        current, following = following, current + following
    return current


@entry("numbers", ["float", "float"], "float",
       "Returns the length of the longest side of a right triangle from its two shorter sides; signs are ignored and two zeros give 0.0.")
def hypotenuse(first_side, second_side):
    return math.hypot(first_side, second_side)


@entry("numbers", ["int"], "int",
       "Returns the sum of all whole numbers from 1 to the number; zero and negative numbers give 0.")
def sum_up_to(number):
    if number <= 0:
        return 0
    return number * (number + 1) // 2


@entry("numbers", ["int"], "str",
       "Returns a number of seconds written as hours:minutes:seconds, so 3661 gives \"1:01:01\"; negative numbers count as 0.")
def seconds_to_clock(seconds):
    minutes, rest = divmod(max(seconds, 0), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02d}:{rest:02d}"


# ---------------------------------------------------------------------------
# Part 3: truth
# ---------------------------------------------------------------------------

@entry("truth", ["list[int]", "int"], "bool",
       "Returns True if the value occurs in the list; an empty list gives False.")
def contains_value(values, value):
    return value in values


@entry("truth", ["str", "str"], "bool",
       "Returns True if part occurs somewhere in the text, with upper and lower case being different; an empty part gives True.")
def contains_text(text, part):
    return part in text


@entry("truth", ["int", "int"], "bool",
       "Returns True if the number can be divided by the divisor without remainder; a divisor of zero gives False.")
def is_divisible_by(number, divisor):
    return divisor != 0 and number % divisor == 0


@entry("truth", ["list[bool]"], "bool",
       "Returns True if every truth value in the list is True; an empty list gives True.")
def all_true(flags):
    return all(flags)


@entry("truth", ["list[bool]"], "bool",
       "Returns True if at least one truth value in the list is True; an empty list gives False.")
def any_true(flags):
    return any(flags)


@entry("truth", ["int", "int", "int"], "bool",
       "Returns True if the number lies from low to high, both included; if low is greater than high the result is False.")
def is_in_range(number, low, high):
    return low <= number <= high


@entry("truth", ["str"], "bool",
       "Returns True if the text is empty or contains only whitespace.")
def is_blank(text):
    return text.strip() == ""


@entry("truth", ["list[int]"], "bool",
       "Returns True if no number is smaller than the one before it; lists with fewer than two numbers give True.")
def is_sorted(values):
    return all(a <= b for a, b in zip(values, values[1:]))


@entry("truth", ["str", "str"], "bool",
       "Returns True if the text begins with the given prefix; an empty prefix gives True.")
def starts_with(text, prefix):
    return text.startswith(prefix)


@entry("truth", ["int"], "bool",
       "Returns True if the number is prime, meaning at least 2 and divisible only by 1 and itself; numbers below 2 give False.")
def is_prime(number):
    if number < 2:
        return False
    return all(number % d != 0 for d in range(2, math.isqrt(number) + 1))


@entry("truth", ["bool", "bool"], "bool",
       "Returns True if exactly one of the two truth values is True; two equal values give False.")
def exactly_one(first, second):
    return first != second


@entry("truth", ["list[int]"], "bool",
       "Returns True if some number occurs more than once in the list; an empty list gives False.")
def has_duplicates(values):
    return len(set(values)) < len(values)


@entry("truth", ["str"], "bool",
       "Returns True if the text consists only of the digits 0 to 9; empty text gives False.")
def is_all_digits(text):
    return text != "" and all(char in "0123456789" for char in text)


@entry("truth", ["str", "str"], "bool",
       "Returns True if the two texts are the same when upper and lower case are treated as equal; two empty texts give True.")
def equal_ignoring_case(first, second):
    return first.casefold() == second.casefold()


@entry("truth", ["float", "float", "float"], "bool",
       "Returns True if the two numbers differ by at most the tolerance; a negative tolerance gives False.")
def is_close(first, second, tolerance):
    return abs(first - second) <= tolerance


@entry("truth", ["str", "str"], "bool",
       "Returns True if the text finishes with the given suffix; an empty suffix gives True.")
def ends_with(text, suffix):
    return text.endswith(suffix)


@entry("truth", ["list[int]"], "bool",
       "Returns True if all numbers in the list are the same; lists with fewer than two numbers give True.")
def all_equal(values):
    return len(set(values)) <= 1


@entry("truth", ["list[int]", "list[int]"], "bool",
       "Returns True if every number of the first list also occurs in the second, ignoring how often; an empty first list gives True.")
def is_contained_in(first, second):
    return set(first) <= set(second)


@entry("truth", ["int"], "bool",
       "Returns True if the year is a leap year: divisible by 4, but not by 100 unless also by 400; zero and negative years follow the same rule.")
def is_leap_year(year):
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


@entry("truth", ["str", "str"], "bool",
       "Returns True if both texts use the same characters equally often, ignoring case and whitespace; two empty texts give True.")
def are_anagrams(first, second):
    return sorted("".join(first.lower().split())) == sorted("".join(second.lower().split()))


@entry("truth", ["int", "int"], "bool",
       "Returns True if both numbers are positive, both are negative, or both are zero; zero matches only zero.")
def have_same_sign(first, second):
    return (first > 0) == (second > 0) and (first < 0) == (second < 0)


@entry("truth", ["str", "str"], "bool",
       "Returns True if the first text sorts before the second by character codes, where capitals A-Z come before small a-z; equal texts give False.")
def comes_before(first, second):
    return first < second


@entry("truth", ["int"], "bool",
       "Returns True if the number is a whole number multiplied by itself, such as 0, 1, 4 or 9; negative numbers give False.")
def is_perfect_square(number):
    return number >= 0 and math.isqrt(number) ** 2 == number


@entry("truth", ["bool", "bool"], "bool",
       "Returns True unless the condition is True and the result is False, the logical \"if condition then result\"; a False condition gives True.")
def implies(condition, result):
    return (not condition) or result


@entry("truth", ["list[bool]"], "bool",
       "Returns True if more than half of the truth values are True; an exact half or an empty list gives False.")
def majority_true(flags):
    return 2 * sum(flags) > len(flags)


# ---------------------------------------------------------------------------
# Part 4: pairs
# ---------------------------------------------------------------------------

@entry("pairs", ["list[int]", "list[int]"], "list[tuple[int,int]]",
       "Returns pairs of the numbers at the same position in both lists; extra numbers in the longer list are ignored.")
def zip_lists(first, second):
    return list(zip(first, second))


@entry("pairs", ["list[tuple[str,int]]", "str", "int"], "int",
       "Returns the value of the first pair with the given key, or the default if the key is missing.")
def look_up(pairs, key, default):
    for name, value in pairs:
        if name == key:
            return value
    return default


@entry("pairs", ["list[tuple[int,int]]"], "tuple[list[int],list[int]]",
       "Returns two lists, one with all first components and one with all second components; an empty list gives two empty lists.")
def unzip_pairs(pairs):
    return ([first for first, _ in pairs], [second for _, second in pairs])


@entry("pairs", ["list[tuple[str,int]]", "str", "int"], "list[tuple[str,int]]",
       "Returns a new list where the first pair with the key has the given value; if the key is missing, a new pair is added at the end.")
def set_value(pairs, key, value):
    result = list(pairs)
    for index, (name, _) in enumerate(result):
        if name == key:
            result[index] = (key, value)
            return result
    return result + [(key, value)]


@entry("pairs", ["list[tuple[str,int]]"], "list[tuple[str,int]]",
       "Returns the pairs sorted by their second component, smallest first; pairs with equal second components keep their order.")
def sort_by_second(pairs):
    return sorted(pairs, key=lambda pair: pair[1])


@entry("pairs", ["list[tuple[str,int]]"], "list[tuple[str,list[int]]]",
       "Returns each key once, in order of first appearance, paired with the list of all its values; an empty list gives an empty list.")
def group_by_key(pairs):
    groups = {}
    for key, value in pairs:
        groups.setdefault(key, []).append(value)
    return list(groups.items())


@entry("pairs", ["tuple[int,int]"], "tuple[int,int]",
       "Returns the pair with its two components exchanged; a pair of equal numbers stays the same.")
def swap_pair(pair):
    first, second = pair
    return (second, first)


@entry("pairs", ["list[tuple[str,int]]", "str"], "list[tuple[str,int]]",
       "Returns the pairs without any pair that has the given key; if the key is missing, all pairs are kept.")
def remove_key(pairs, key):
    return [pair for pair in pairs if pair[0] != key]


@entry("pairs", ["list[tuple[str,int]]", "str"], "bool",
       "Returns True if at least one pair has the given key; an empty list gives False.")
def has_key(pairs, key):
    return any(name == key for name, _ in pairs)


@entry("pairs", ["list[tuple[str,int]]"], "list[tuple[str,int]]",
       "Returns each key once, in order of first appearance, paired with the sum of its values; an empty list gives an empty list.")
def sum_by_key(pairs):
    totals = {}
    for key, value in pairs:
        totals[key] = totals.get(key, 0) + value
    return list(totals.items())


@entry("pairs", ["list[str]"], "list[tuple[int,str]]",
       "Returns each text paired with its number in the list, counting from 1; an empty list gives an empty list.")
def number_items(items):
    return list(enumerate(items, start=1))


@entry("pairs", ["list[tuple[str,int]]"], "list[tuple[str,int]]",
       "Returns the pairs sorted by their first component in character code order; pairs with equal first components keep their order.")
def sort_by_first(pairs):
    return sorted(pairs, key=lambda pair: pair[0])


@entry("pairs", ["list[tuple[str,int]]"], "str",
       "Returns the key of the pair with the largest value, the first one if several are equal; an empty list gives empty text.")
def key_of_largest(pairs):
    if not pairs:
        return ""
    return max(pairs, key=lambda pair: pair[1])[0]


@entry("pairs", ["list[tuple[str,int]]", "list[tuple[str,int]]"], "list[tuple[str,int]]",
       "Returns the pairs of both lists combined with each key once, in order of first appearance; the last value given for a key wins, so the second list overrides the first.")
def merge_pairs(first, second):
    merged = {}
    for key, value in first + second:
        merged[key] = value
    return list(merged.items())


@entry("pairs", ["list[int]"], "tuple[int,int]",
       "Returns the smallest and the largest number of the list as a pair; an empty list gives (0, 0).")
def smallest_and_largest(values):
    if not values:
        return (0, 0)
    return (min(values), max(values))


@entry("pairs", ["list[int]"], "list[tuple[int,int]]",
       "Returns each number paired with the number right after it; lists with fewer than two numbers give an empty list.")
def adjacent_pairs(values):
    return list(zip(values, values[1:]))


@entry("pairs", ["list[int]", "list[int]"], "list[tuple[int,int]]",
       "Returns every pair of one number from the first list and one from the second, going through the second list for each first number; an empty list on either side gives an empty list.")
def all_combinations(first, second):
    return [(a, b) for a in first for b in second]


@entry("pairs", ["list[tuple[str,int]]", "str", "int"], "list[tuple[str,int]]",
       "Returns a new list where the amount is added to the value of the first pair with the key; if the key is missing, a pair of key and amount is added at the end.")
def increase_value(pairs, key, amount):
    result = list(pairs)
    for index, (name, value) in enumerate(result):
        if name == key:
            result[index] = (key, value + amount)
            return result
    return result + [(key, amount)]


@entry("pairs", ["list[tuple[str,int]]", "int"], "list[str]",
       "Returns the keys of all pairs that have the given value, in their original order; if there are none, the list is empty.")
def keys_with_value(pairs, value):
    return [key for key, number in pairs if number == value]


@entry("pairs", ["list[int]", "int"], "tuple[list[int],list[int]]",
       "Returns the numbers before the position (counting from 0) and the numbers from it onward as two lists; a negative position counts as 0, and one past the end leaves the second list empty.")
def split_at_position(values, position):
    cut = max(position, 0)
    return (values[:cut], values[cut:])


@entry("pairs", ["list[tuple[str,int]]"], "list[str]",
       "Returns each different key once, in order of first appearance; an empty list gives an empty list.")
def distinct_keys(pairs):
    return list(dict.fromkeys(key for key, _ in pairs))


@entry("pairs", ["list[int]", "list[int]", "int"], "list[tuple[int,int]]",
       "Returns pairs of the numbers at the same position in both lists, using the fill number where the shorter list has ended; two empty lists give an empty list.")
def zip_with_fill(first, second, fill):
    return list(zip_longest(first, second, fillvalue=fill))


@entry("pairs", ["tuple[int,int]", "tuple[int,int]"], "tuple[int,int]",
       "Returns a pair with the sum of the first components and the sum of the second components; adding (0, 0) changes nothing.")
def add_pairs(first, second):
    return (first[0] + second[0], first[1] + second[1])


@entry("pairs", ["list[int]"], "list[tuple[int,int]]",
       "Returns every pair of numbers at two different positions, the earlier one first; lists with fewer than two numbers give an empty list.")
def pairs_within(values):
    return list(combinations(values, 2))


@entry("pairs", ["list[tuple[int,int]]"], "list[int]",
       "Returns one list with the components of all pairs in order, first then second of each pair; an empty list gives an empty list.")
def flatten_pairs(pairs):
    return [number for pair in pairs for number in pair]
