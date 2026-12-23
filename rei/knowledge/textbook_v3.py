import math
import re
import string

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


# ---------------------------------------------------------------- numbers


@entry("numbers", ["int"], "int",
       "Returns -1 for a negative number, 0 for zero and 1 for a positive number.")
def sign(number):
    if number < 0:
        return -1
    if number > 0:
        return 1
    return 0


@entry("numbers", ["int", "int"], "int",
       "Returns -1, 0 or 1 when the first number is smaller than, equal to or larger than the second.")
def compare_numbers(first, second):
    if first < second:
        return -1
    if first > second:
        return 1
    return 0


@entry("numbers", ["int"], "str",
       "Returns the grade letter of a score: A from 90, B from 80, C from 70, D from 60, and F for everything below.")
def letter_grade(score):
    for limit, letter in [(90, "A"), (80, "B"), (70, "C"), (60, "D")]:
        if score >= limit:
            return letter
    return "F"


@entry("numbers", ["float"], "int",
       "Returns the largest whole number that is not above the number, so -2.5 gives -3.")
def floor_number(number):
    return math.floor(number)


@entry("numbers", ["float"], "int",
       "Returns the smallest whole number that is not below the number, so -2.5 gives -2.")
def ceiling_number(number):
    return math.ceil(number)


@entry("numbers", ["float"], "float",
       "Returns the part of the number after the decimal point, always without a sign, so -2.5 gives 0.5.")
def fractional_part(number):
    return float(abs(number) % 1)


@entry("numbers", ["float", "float"], "float",
       "Returns what percentage the first amount is of the second, unrounded; 0.0 if the second amount is zero.")
def percentage_share(part, whole):
    if whole == 0:
        return 0.0
    return float(100.0 * part / whole)


@entry("numbers", ["float", "float"], "float",
       "Returns the area of a rectangle with the given width and height; a negative side counts as 0.")
def rectangle_area(width, height):
    return float(max(0.0, width) * max(0.0, height))


@entry("numbers", ["float", "float"], "float",
       "Returns the distance around a rectangle with the given width and height; a negative side counts as 0.")
def rectangle_perimeter(width, height):
    return float(2 * (max(0.0, width) + max(0.0, height)))


@entry("numbers", ["float"], "float",
       "Returns the area of a circle with the given radius; a negative radius counts as 0.")
def circle_area(radius):
    radius = max(0.0, radius)
    return float(math.pi * radius * radius)


@entry("numbers", ["float"], "float",
       "Returns the distance around a circle with the given radius; a negative radius counts as 0.")
def circle_circumference(radius):
    return float(2 * math.pi * max(0.0, radius))


@entry("numbers", ["float", "float", "float"], "float",
       "Returns the value a given fraction of the way from the first number to the second; 0 gives the first, 1 the second, and fractions outside 0 to 1 go beyond them.")
def linear_interpolate(start, end, fraction):
    return float(start + (end - start) * fraction)


@entry("numbers", ["int", "int", "int"], "int",
       "Returns the number of seconds in the given hours, minutes and seconds; values above 59 are allowed and negative values are subtracted.")
def to_total_seconds(hours, minutes, seconds):
    return hours * 3600 + minutes * 60 + seconds


@entry("numbers", ["int", "int"], "int",
       "Returns the number of days in a month (1 to 12, first argument) of a year (second argument), with leap years by today's calendar rule; 0 for a month outside 1 to 12.")
def days_in_month(month, year):
    if month < 1 or month > 12:
        return 0
    if month == 2:
        is_leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
        return 29 if is_leap else 28
    return 30 if month in (4, 6, 9, 11) else 31


@entry("numbers", ["int", "list[int]"], "list[int]",
       "Returns how many of each coin to use, in the order of the coin list, when always taking the largest coin first; coins of 0 or less are not used, a repeated coin is used only at its first place, a rest that cannot be paid is ignored, and an amount below 1 needs no coins.")
def make_change(amount, coins):
    counts = [0] * len(coins)
    for i in sorted(range(len(coins)), key=lambda i: -coins[i]):
        if coins[i] > 0 and amount > 0:
            counts[i] = amount // coins[i]
            amount = amount % coins[i]
    return counts


@entry("numbers", ["int", "int"], "int",
       "Returns the sum of all whole numbers from the first to the second, both included; 0 if the first is larger than the second.")
def sum_of_range(first, last):
    return sum(range(first, last + 1))


@entry("numbers", ["int", "int", "int"], "list[int]",
       "Returns the numbers from a start towards an end (end not included) in steps of a given size, where a negative step counts down; an empty list if the step is 0 or leads away from the end.")
def range_with_step(start, end, step):
    if step == 0:
        return []
    return list(range(start, end, step))


@entry("numbers", ["int"], "list[int]",
       "Returns the whole numbers from n down to zero, both included; an empty list for a negative n.")
def countdown(n):
    return list(range(n, -1, -1))


@entry("numbers", ["int"], "list[int]",
       "Returns the first n Fibonacci numbers, starting with 0 and 1; an empty list for n below 1, and never more than 90 numbers.")
def fibonacci_list(n):
    numbers = []
    current, following = 0, 1
    for _ in range(min(n, 90)):
        numbers.append(current)
        current, following = following, current + following
    return numbers


@entry("numbers", ["int", "int"], "list[int]",
       "Returns the first so many multiples (second argument) of a number (first argument), starting with the number itself; an empty list if the count is below 1.")
def multiples_of(number, count):
    return [number * i for i in range(1, count + 1)]


@entry("numbers", ["int"], "int",
       "Returns how many steps it takes to reach 1 when an even number is halved and an odd number is tripled plus one; -1 for a number below 1.")
def collatz_steps(number):
    if number < 1:
        return -1
    steps = 0
    while number != 1:
        number = number // 2 if number % 2 == 0 else 3 * number + 1
        steps += 1
    return steps


@entry("numbers", ["int"], "int",
       "Returns the sum of the decimal digits of a number; a minus sign is ignored.")
def sum_digits(number):
    return sum(int(digit) for digit in str(abs(number)))


@entry("numbers", ["int"], "int",
       "Returns the number with its digits in opposite order; a minus sign stays, and zeros that come to the front disappear.")
def reverse_number(number):
    return sign(number) * int(str(abs(number))[::-1])


@entry("numbers", ["int"], "list[int]",
       "Returns the decimal digits of a number from left to right; a minus sign is ignored and 0 gives [0].")
def number_to_digits(number):
    return [int(digit) for digit in str(abs(number))]


@entry("numbers", ["list[int]"], "int",
       "Returns the number formed by a list of decimal digits; items outside 0 to 9 are skipped, and 0 is returned if no digit is left.")
def digits_to_number(digits):
    number = 0
    for digit in digits:
        if 0 <= digit <= 9:
            number = number * 10 + digit
    return number


@entry("numbers", ["int"], "bool",
       "Returns whether a number reads the same in both directions; always False for negative numbers.")
def is_palindrome_number(number):
    return number >= 0 and str(number) == str(number)[::-1]


@entry("numbers", ["int", "int"], "str",
       "Returns the digits of a non-negative number in a base from 2 to 36 as text, with small letters for digits above 9; empty text for a negative number or another base.")
def to_base(number, base):
    if number < 0 or base < 2 or base > 36:
        return ""
    symbols = string.digits + string.ascii_lowercase
    text = symbols[number % base]
    while number >= base:
        number //= base
        text = symbols[number % base] + text
    return text


@entry("numbers", ["str", "int"], "int",
       "Returns the number that a text of digits in a base from 2 to 36 stands for, with small or capital letters for digits above 9; -1 for an empty text, a wrong character or another base.")
def from_base(text, base):
    if text == "" or base < 2 or base > 36:
        return -1
    symbols = (string.digits + string.ascii_lowercase)[:base]
    number = 0
    for char in text.lower():
        if char not in symbols:
            return -1
        number = number * base + symbols.index(char)
    return number


@entry("numbers", ["int", "int"], "int",
       "Returns the largest number that divides both numbers, ignoring minus signs; if one number is 0 it is the other one, and 0 for two zeros.")
def greatest_common_divisor(a, b):
    a, b = abs(a), abs(b)
    while b != 0:
        a, b = b, a % b
    return a


@entry("numbers", ["int"], "int",
       "Returns how many positive divisors a number has, including 1 and itself; 0 for a number below 1.")
def count_divisors(number):
    return sum(1 for d in range(1, number + 1) if number % d == 0)


@entry("numbers", ["int"], "int",
       "Returns the sum of the positive divisors of a number that are smaller than the number; 0 for a number below 2.")
def sum_proper_divisors(number):
    return sum(d for d in range(1, number // 2 + 1) if number % d == 0)


@entry("numbers", ["int"], "bool",
       "Returns whether a number equals the sum of its smaller positive divisors; False for a number below 2.")
def is_perfect_number(number):
    return number > 1 and sum_proper_divisors(number) == number


@entry("numbers", ["int"], "list[int]",
       "Returns all primes not above n in rising order, found by crossing out multiples; an empty list for n below 2.")
def primes_up_to(n):
    if n < 2:
        return []
    is_open = [False, False] + [True] * (n - 1)
    for number in range(2, math.isqrt(n) + 1):
        if is_open[number]:
            for multiple in range(number * number, n + 1, number):
                is_open[multiple] = False
    return [number for number in range(n + 1) if is_open[number]]


@entry("numbers", ["int"], "int",
       "Returns the smallest prime greater than the number; 2 for every number below 2.")
def next_prime(number):
    candidate = max(number + 1, 2)
    while any(candidate % d == 0 for d in range(2, math.isqrt(candidate) + 1)):
        candidate += 1
    return candidate


@entry("numbers", ["int", "int"], "bool",
       "Returns whether two numbers share no positive divisor except 1; minus signs are ignored, and 0 is coprime only to 1 and -1.")
def is_coprime(a, b):
    return greatest_common_divisor(a, b) == 1


@entry("numbers", ["int", "int"], "tuple[int,int]",
       "Returns the numerator and denominator in lowest terms with a positive denominator; (0, 0) if the denominator is 0.")
def simplify_fraction(numerator, denominator):
    if denominator == 0:
        return (0, 0)
    divisor = greatest_common_divisor(numerator, denominator)
    if denominator < 0:
        divisor = -divisor
    return (numerator // divisor, denominator // divisor)


@entry("numbers", ["float", "float"], "float",
       "Returns the first number divided by the second; 0.0 when dividing by zero.")
def safe_divide(dividend, divisor):
    if divisor == 0:
        return 0.0
    return float(dividend / divisor)


# ---------------------------------------------------------------- text

@entry("text", ["str"], "bool",
       "Returns whether a character is one of the digits 0 to 9; False if the text is not exactly one character.")
def is_digit(char):
    return len(char) == 1 and char in string.digits


@entry("text", ["str"], "bool",
       "Returns whether a character is one of the letters a to z or A to Z; False if the text is not exactly one character.")
def is_letter(char):
    return len(char) == 1 and char in string.ascii_letters


@entry("text", ["str"], "bool",
       "Returns whether a character is one of the vowels a, e, i, o, u, small or capital; False if the text is not exactly one character.")
def is_vowel(char):
    return len(char) == 1 and char in "aeiouAEIOU"


@entry("text", ["str"], "bool",
       "Returns whether a character is a capital letter A to Z; False if the text is not exactly one character.")
def is_uppercase(char):
    return len(char) == 1 and char in string.ascii_uppercase


@entry("text", ["str"], "bool",
       "Returns whether a character is a small letter a to z; False if the text is not exactly one character.")
def is_lowercase(char):
    return len(char) == 1 and char in string.ascii_lowercase


@entry("text", ["str"], "bool",
       "Returns whether a character is a space, tab or line break; False if the text is not exactly one character.")
def is_whitespace(char):
    return len(char) == 1 and char in " \t\n\r"


@entry("text", ["str"], "int",
       "Returns the number a digit character 0 to 9 stands for; -1 if the text is not a single digit.")
def digit_value(char):
    return int(char) if is_digit(char) else -1


@entry("text", ["str"], "int",
       "Returns the position of a letter in the alphabet, from 1 for a or A to 26 for z or Z; -1 if the text is not a single letter.")
def letter_position(char):
    if not is_letter(char):
        return -1
    return string.ascii_lowercase.index(char.lower()) + 1


@entry("text", ["str", "int"], "str",
       "Returns the letter a given number of places further in the alphabet, wrapping around and keeping small or capital; negative places go back, and a text that is not a single letter is returned unchanged.")
def shift_letter(char, places):
    if not is_letter(char):
        return char
    alphabet = string.ascii_uppercase if is_uppercase(char) else string.ascii_lowercase
    return alphabet[(alphabet.index(char) + places) % 26]


@entry("text", ["str"], "str",
       "Returns the word with a capital first letter and small letters after it; empty text stays empty.")
def capitalize_word(word):
    return word[:1].upper() + word[1:].lower()


@entry("text", ["str", "str"], "int",
       "Returns -1, 0 or 1 when the first text comes before, equals or comes after the second in dictionary order by character code, so capitals come before small letters.")
def compare_texts(first, second):
    if first < second:
        return -1
    if first > second:
        return 1
    return 0


@entry("text", ["str"], "int",
       "Returns the whole number written in a text, with an optional sign and spaces around it; 0 if the text is not a whole number.")
def text_to_int(text):
    text = text.strip()
    if re.fullmatch(r"[+-]?[0-9]+", text):
        return int(text)
    return 0


@entry("text", ["str"], "float",
       "Returns the decimal number written in a text with a point, an optional sign and spaces around it; 0.0 if the text is not such a number.")
def text_to_float(text):
    text = text.strip()
    if re.fullmatch(r"[+-]?([0-9]+\.?[0-9]*|\.[0-9]+)", text):
        return float(text)
    return 0.0


@entry("text", ["float", "int"], "str",
       "Returns the number as text with a fixed number of decimal places, limited to 0 to 20; it is rounded to the nearest value, exact halves go to the even digit, and zero never has a minus sign.")
def format_decimal(number, places):
    places = min(max(places, 0), 20)
    text = f"{number:.{places}f}"
    return text.lstrip("-") if float(text) == 0 else text


@entry("text", ["str", "str"], "int",
       "Returns how often a character occurs in a text; 0 if the second text is not exactly one character.")
def count_char(text, char):
    return text.count(char) if len(char) == 1 else 0


@entry("text", ["str", "str"], "str",
       "Returns the text without any occurrence of a given character; unchanged if the second text is not exactly one character.")
def remove_char(text, char):
    return text.replace(char, "") if len(char) == 1 else text


@entry("text", ["str", "int", "str"], "str",
       "Returns the text with a piece inserted before the given position, counted from 0; a negative position means the start and a too large one the end.")
def insert_text(text, position, piece):
    position = max(position, 0)
    return text[:position] + piece + text[position:]


@entry("text", ["str"], "str",
       "Returns only the letters a to z and A to Z of a text in their order; empty text if there are none.")
def keep_letters(text):
    return "".join(char for char in text if is_letter(char))


@entry("text", ["str", "int", "str"], "str",
       "Returns the text filled up on the right with a character to a given length; a text that is long enough stays unchanged, only the first character of the filler is used, and an empty filler means a space.")
def pad_right(text, length, filler):
    char = filler[0] if filler else " "
    return text + char * (length - len(text))


@entry("text", ["str"], "bool",
       "Returns whether a text reads the same in both directions, comparing every character exactly, including spaces and capitals; True for empty text.")
def is_palindrome_text(text):
    return text == text[::-1]


@entry("text", ["str"], "str",
       "Returns the text with only the first occurrence of each character kept; small and capital letters are different characters.")
def remove_repeated_chars(text):
    return "".join(dict.fromkeys(text))


@entry("text", ["str"], "str",
       "Returns the text with capitals turned into small letters and small letters into capitals; other characters stay.")
def swap_case(text):
    return text.swapcase()


@entry("text", ["str"], "str",
       "Returns the words of the text in opposite order, joined by single spaces; empty text if there are no words.")
def reverse_words(text):
    return " ".join(reversed(text.split()))


@entry("text", ["str"], "str",
       "Returns the first characters of the words of a name as capitals, without spaces or points; empty text if there are no words.")
def initials(name):
    return "".join(word[0].upper() for word in name.split())


@entry("text", ["str"], "list[tuple[str,int]]",
       "Returns each different character of a text with how often it occurs, in order of first appearance; an empty list for empty text.")
def char_frequencies(text):
    counts = {}
    for char in text:
        counts[char] = counts.get(char, 0) + 1
    return list(counts.items())


@entry("text", ["str"], "list[tuple[str,int]]",
       "Returns each different word of a text with how often it occurs, in order of first appearance; words are separated by white space, and capitals and punctuation make words different.")
def word_frequencies(text):
    counts = {}
    for word in text.split():
        counts[word] = counts.get(word, 0) + 1
    return list(counts.items())


@entry("text", ["str"], "str",
       "Returns the first character that occurs only once in the text; empty text if there is none.")
def first_unique_char(text):
    for char in text:
        if text.count(char) == 1:
            return char
    return ""


@entry("text", ["str"], "bool",
       "Returns whether a text contains every letter from a to z, small or capital.")
def is_pangram(text):
    lowered = text.lower()
    return all(letter in lowered for letter in string.ascii_lowercase)


@entry("text", ["str", "str"], "str",
       "Returns the longest beginning that two texts share; empty text if they differ from the first character on.")
def common_prefix(first, second):
    length = 0
    while length < min(len(first), len(second)) and first[length] == second[length]:
        length += 1
    return first[:length]


@entry("text", ["str"], "list[tuple[str,int]]",
       "Returns each run of equal characters as the character and the length of the run; an empty list for empty text.")
def run_length_encode(text):
    runs = []
    for char in text:
        if runs and runs[-1][0] == char:
            runs[-1] = (char, runs[-1][1] + 1)
        else:
            runs.append((char, 1))
    return runs


@entry("text", ["list[tuple[str,int]]"], "str",
       "Returns the text described by a list of characters and run lengths; a run length below 1 adds nothing, and a longer text in place of a character is repeated as a whole.")
def run_length_decode(runs):
    return "".join(char * length for char, length in runs)


@entry("text", ["str", "int"], "str",
       "Returns the text with every letter a to z and A to Z shifted by a number of places in the alphabet, wrapping around; negative places shift back and other characters stay.")
def caesar_encrypt(text, places):
    return "".join(shift_letter(char, places) for char in text)


@entry("text", ["str", "list[tuple[str,str]]"], "str",
       "Returns the text with each character replaced as the (character, replacement) pairs say and others left alone; the first pair of a repeated character counts, and keys that are not one character have no effect.")
def translate_chars(text, pairs):
    table = {}
    for char, replacement in pairs:
        table.setdefault(char, replacement)
    return "".join(table.get(char, char) for char in text)


@entry("text", ["str", "str"], "bool",
       "Returns whether the characters of the first text occur in the second in the same order, possibly with others between them; True if the first text is empty.")
def is_subsequence(short, long):
    matched = 0
    for char in long:
        if matched < len(short) and short[matched] == char:
            matched += 1
    return matched == len(short)


@entry("text", ["str", "str"], "int",
       "Returns at how many positions two texts of equal length differ; -1 if their lengths are not equal.")
def hamming_distance(first, second):
    if len(first) != len(second):
        return -1
    return sum(1 for a, b in zip(first, second) if a != b)


@entry("text", ["str", "int"], "list[str]",
       "Returns the words of a text arranged in lines no longer than a given width, with single spaces between words; a word longer than the width gets a line of its own, and a text without words gives an empty list.")
def wrap_text(text, width):
    lines = []
    for word in text.split():
        if lines and len(lines[-1]) + 1 + len(word) <= width:
            lines[-1] += " " + word
        else:
            lines.append(word)
    return lines


@entry("text", ["str"], "bool",
       "Returns whether a text begins with a letter a to z, A to Z or underscore and continues only with such letters, digits or underscores; False for empty text.")
def is_valid_identifier(text):
    return re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", text) is not None


@entry("text", ["int"], "str",
       "Returns the Roman numeral in capitals for a number from 1 to 3999; empty text for any other number.")
def int_to_roman(number):
    if number < 1 or number > 3999:
        return ""
    symbols = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
               (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
    text = ""
    for value, symbol in symbols:
        text += symbol * (number // value)
        number %= value
    return text


@entry("text", ["str"], "int",
       "Returns the number from 1 to 3999 that a correctly written Roman numeral in capitals stands for; 0 for any other text.")
def roman_to_int(text):
    values = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
    total = 0
    previous = 0
    for char in reversed(text):
        value = values.get(char, 0)
        total += value if value >= previous else -value
        previous = max(previous, value)
    return total if int_to_roman(total) == text else 0


# ---------------------------------------------------------------- lists

@entry("lists", ["list[int]", "int", "int"], "list[int]",
       "Returns the list with an item (third argument) inserted before the given position (second argument), counted from 0; a negative position means the start and a too large one the end.")
def insert_at(items, position, item):
    position = max(position, 0)
    return items[:position] + [item] + items[position:]


@entry("lists", ["list[int]", "int"], "list[int]",
       "Returns the list without the first occurrence of a value; an unchanged copy if the value is missing.")
def remove_first_match(items, value):
    result = list(items)
    if value in result:
        result.remove(value)
    return result


@entry("lists", ["list[int]", "int", "int"], "list[int]",
       "Returns the list with the item at a given position (second argument, counted from 0) replaced by a new item (third argument); an unchanged copy if the position is outside the list.")
def replace_at(items, position, item):
    result = list(items)
    if 0 <= position < len(result):
        result[position] = item
    return result


@entry("lists", ["list[int]", "int", "int"], "list[int]",
       "Returns the list with every occurrence of one value (second argument) replaced by another (third argument); an unchanged copy if the value is missing.")
def replace_value(items, old, new):
    return [new if item == old else item for item in items]


@entry("lists", ["list[int]", "int", "int"], "list[int]",
       "Returns the list with the items at two positions, counted from 0, exchanged; an unchanged copy if a position is outside the list.")
def swap_items(items, i, j):
    result = list(items)
    if 0 <= i < len(result) and 0 <= j < len(result):
        result[i], result[j] = result[j], result[i]
    return result


@entry("lists", ["int", "int"], "list[int]",
       "Returns a list holding one value (first argument) a given number of times (second argument); an empty list for a count below 1.")
def repeat_value(value, count):
    return [value] * count


@entry("lists", ["list[int]", "int"], "int",
       "Returns the first position of a value in a list, counted from 0; -1 if the value is missing.")
def index_of(items, value):
    for i, item in enumerate(items):
        if item == value:
            return i
    return -1


@entry("lists", ["list[int]", "int"], "int",
       "Returns the last position of a value in a list, counted from 0; -1 if the value is missing.")
def last_index_of(items, value):
    for i in range(len(items) - 1, -1, -1):
        if items[i] == value:
            return i
    return -1


@entry("lists", ["list[int]", "int"], "int",
       "Returns how many items are greater than a limit; items equal to the limit do not count.")
def count_above(items, limit):
    return sum(1 for item in items if item > limit)


@entry("lists", ["list[int]"], "int",
       "Returns the first position of the smallest item, counted from 0; -1 for an empty list.")
def index_of_min(items):
    if not items:
        return -1
    return items.index(min(items))


@entry("lists", ["list[float]"], "float",
       "Returns the average squared distance of the items from their mean, dividing by the number of items; 0.0 for an empty list.")
def variance(items):
    if not items:
        return 0.0
    mean = sum(items) / len(items)
    return float(sum((item - mean) ** 2 for item in items) / len(items))


@entry("lists", ["list[float]", "list[float]"], "float",
       "Returns the average of the values (first list) in which each counts according to its weight (second list); items without a partner are ignored, negative weights count as 0, and 0.0 is returned if the weights add up to 0.")
def weighted_average(values, weights):
    pairs = [(value, max(0.0, weight)) for value, weight in zip(values, weights)]
    total_weight = sum(weight for _, weight in pairs)
    if total_weight == 0:
        return 0.0
    return float(sum(value * weight for value, weight in pairs) / total_weight)


@entry("lists", ["list[int]"], "list[int]",
       "Returns only the even items in their order; 0 and negative even numbers are included.")
def keep_even(items):
    return [item for item in items if item % 2 == 0]


@entry("lists", ["list[int]", "list[int]"], "list[int]",
       "Returns the sums of the items at the same positions of two lists; extra items of the longer list are ignored.")
def add_lists(first, second):
    return [a + b for a, b in zip(first, second)]


@entry("lists", ["list[int]", "list[int]"], "int",
       "Returns the sum of the products of the items at the same positions of two lists; extra items of the longer list are ignored, and empty lists give 0.")
def dot_product(first, second):
    return sum(a * b for a, b in zip(first, second))


@entry("lists", ["list[int]", "list[int]"], "list[int]",
       "Returns the items of two lists taken in turn, starting with the first list; the extra items of the longer list follow at the end.")
def interleave_lists(first, second):
    result = []
    for a, b in zip(first, second):
        result.extend([a, b])
    shared = min(len(first), len(second))
    return result + first[shared:] + second[shared:]


@entry("lists", ["list[str]"], "list[int]",
       "Returns the length of each text in a list, in the same order; empty text has length 0.")
def word_lengths(words):
    return [len(word) for word in words]


@entry("lists", ["list[str]"], "list[tuple[str,int]]",
       "Returns each different value of a list with how often it occurs, in order of first appearance; an empty list for an empty list.")
def count_occurrences_of_each(items):
    counts = {}
    for item in items:
        counts[item] = counts.get(item, 0) + 1
    return list(counts.items())


@entry("lists", ["list[tuple[str,int]]"], "list[tuple[int,str]]",
       "Returns the (key, value) pairs as (value, key) pairs in the same order; the first pair of a repeated key counts, and if several keys have the same value only the first of them is kept.")
def invert_dict(pairs):
    entries = {}
    for key, value in pairs:
        entries.setdefault(key, value)
    inverted = {}
    for key, value in entries.items():
        inverted.setdefault(value, key)
    return list(inverted.items())


@entry("lists", ["list[tuple[str,int]]", "list[tuple[str,int]]"], "list[tuple[str,int]]",
       "Returns the (key, value) pairs of both lists, with the values of shared keys added, in order of first appearance; within one list the first pair of a repeated key counts.")
def add_counts(first, second):
    totals = {}
    for pairs in (first, second):
        entries = {}
        for key, value in pairs:
            entries.setdefault(key, value)
        for key, value in entries.items():
            totals[key] = totals.get(key, 0) + value
    return list(totals.items())


@entry("lists", ["list[int]", "int"], "list[int]",
       "Returns the different values of a list with one value added at the end, unless it is already there; repeats are dropped.")
def set_add(items, value):
    return list(dict.fromkeys(items + [value]))


@entry("lists", ["list[int]", "list[int]"], "list[int]",
       "Returns the values that are in at least one of two lists, each once, in order of first appearance.")
def set_union(first, second):
    return list(dict.fromkeys(first + second))


@entry("lists", ["list[int]", "list[int]"], "list[int]",
       "Returns the values that are in both lists, each once, in the order of the first list.")
def set_intersection(first, second):
    return [value for value in dict.fromkeys(first) if value in second]


@entry("lists", ["list[int]", "list[int]"], "list[int]",
       "Returns the values that are in the first list but not in the second, each once, in the order of the first list.")
def set_difference(first, second):
    return [value for value in dict.fromkeys(first) if value not in second]


@entry("lists", ["list[int]", "list[int]"], "list[int]",
       "Returns the values that are in exactly one of two lists, each once, first those of the first list and then those of the second.")
def symmetric_difference(first, second):
    return set_difference(first, second) + set_difference(second, first)


@entry("lists", ["list[int]", "list[int]"], "bool",
       "Returns whether two lists have no value in common; True if one of them is empty.")
def are_disjoint(first, second):
    return not set_intersection(first, second)


# ---------------------------------------------------------------- truth

@entry("truth", ["int", "int", "int"], "bool",
       "Returns whether three side lengths can form a triangle, which means any two together are longer than the third; False if a side is 0 or negative.")
def is_valid_triangle(a, b, c):
    return a + b > c and a + c > b and b + c > a


# ---------------------------------------------------------------- pairs

@entry("pairs", ["tuple[float,float]", "tuple[float,float]"], "float",
       "Returns the straight-line distance between two points given as (x, y); 0.0 for equal points.")
def point_distance(first, second):
    return float(math.hypot(second[0] - first[0], second[1] - first[1]))


@entry("pairs", ["tuple[int,int]", "tuple[int,int]"], "int",
       "Returns the distance between two points given as (x, y) when moving only along the axes; 0 for equal points.")
def manhattan_distance(first, second):
    return abs(first[0] - second[0]) + abs(first[1] - second[1])


@entry("pairs", ["tuple[float,float]", "tuple[float,float]"], "tuple[float,float]",
       "Returns the point halfway between two points given as (x, y); for equal points it is that point.")
def midpoint(first, second):
    return (float((first[0] + second[0]) / 2), float((first[1] + second[1]) / 2))


@entry("pairs", ["tuple[int,int]", "tuple[int,int]"], "int",
       "Returns -1, 0 or 1 when the first pair is smaller than, equal to or larger than the second, judged by the first parts, and by the second parts if those are equal.")
def compare_pairs(first, second):
    if first[0] != second[0]:
        return compare_numbers(first[0], second[0])
    return compare_numbers(first[1], second[1])


@entry("pairs", ["tuple[int,int]", "tuple[int,int]"], "bool",
       "Returns whether two ranges, each with both ends included, have at least one number in common; the ends of a range may be given in either order.")
def intervals_overlap(first, second):
    return max(min(first), min(second)) <= min(max(first), max(second))


EXAMPLES = {
    # numbers
    "sign": ([-8], -1),
    "compare_numbers": ([3, 9], -1),
    "letter_grade": ([85], "B"),
    "floor_number": ([-2.5], -3),
    "ceiling_number": ([2.25], 3),
    "fractional_part": ([3.75], 0.75),
    "percentage_share": ([25.0, 200.0], 12.5),
    "rectangle_area": ([3.0, 2.5], 7.5),
    "rectangle_perimeter": ([3.0, 2.5], 11.0),
    "circle_area": ([2.0], 12.566370614359172),
    "circle_circumference": ([1.0], 6.283185307179586),
    "linear_interpolate": ([10.0, 20.0, 0.25], 12.5),
    "to_total_seconds": ([1, 2, 3], 3723),
    "days_in_month": ([2, 2024], 29),
    "make_change": ([68, [1, 25, 10, 5]], [3, 2, 1, 1]),
    "sum_of_range": ([3, 6], 18),
    "range_with_step": ([2, 11, 3], [2, 5, 8]),
    "countdown": ([4], [4, 3, 2, 1, 0]),
    "fibonacci_list": ([8], [0, 1, 1, 2, 3, 5, 8, 13]),
    "multiples_of": ([7, 4], [7, 14, 21, 28]),
    "collatz_steps": ([6], 8),
    "sum_digits": ([472], 13),
    "reverse_number": ([-1230], -321),
    "number_to_digits": ([507], [5, 0, 7]),
    "digits_to_number": ([[4, 0, 2]], 402),
    "is_palindrome_number": ([1221], True),
    "to_base": ([10, 2], "1010"),
    "from_base": (["ff", 16], 255),
    "greatest_common_divisor": ([12, 18], 6),
    "count_divisors": ([12], 6),
    "sum_proper_divisors": ([12], 16),
    "is_perfect_number": ([28], True),
    "primes_up_to": ([20], [2, 3, 5, 7, 11, 13, 17, 19]),
    "next_prime": ([14], 17),
    "is_coprime": ([8, 15], True),
    "simplify_fraction": ([6, -8], (-3, 4)),
    "safe_divide": ([7.0, 2.0], 3.5),
    # text
    "is_digit": (["7"], True),
    "is_letter": (["q"], True),
    "is_vowel": (["E"], True),
    "is_uppercase": (["G"], True),
    "is_lowercase": (["G"], False),
    "is_whitespace": (["\t"], True),
    "digit_value": (["8"], 8),
    "letter_position": (["d"], 4),
    "shift_letter": (["y", 3], "b"),
    "capitalize_word": (["pYTHON"], "Python"),
    "compare_texts": (["apple", "banana"], -1),
    "text_to_int": ([" -42 "], -42),
    "text_to_float": (["2.75"], 2.75),
    "format_decimal": ([3.14159, 2], "3.14"),
    "count_char": (["banana", "a"], 3),
    "remove_char": (["banana", "a"], "bnn"),
    "insert_text": (["held", 3, "lo wor"], "hello word"),
    "keep_letters": (["a1-B2 c"], "aBc"),
    "pad_right": (["cat", 6, "."], "cat..."),
    "is_palindrome_text": (["level"], True),
    "remove_repeated_chars": (["banana"], "ban"),
    "swap_case": (["Hello 1"], "hELLO 1"),
    "reverse_words": (["one two three"], "three two one"),
    "initials": (["ada king lovelace"], "AKL"),
    "char_frequencies": (["hello"], [("h", 1), ("e", 1), ("l", 2), ("o", 1)]),
    "word_frequencies": (["the cat and the dog"], [("the", 2), ("cat", 1), ("and", 1), ("dog", 1)]),
    "first_unique_char": (["aabcb"], "c"),
    "is_pangram": (["The quick brown fox jumps over the lazy dog"], True),
    "common_prefix": (["flower", "flow chart"], "flow"),
    "run_length_encode": (["aaabcc"], [("a", 3), ("b", 1), ("c", 2)]),
    "run_length_decode": ([[("a", 3), ("b", 1), ("c", 2)]], "aaabcc"),
    "caesar_encrypt": (["Hello, Zoe!", 3], "Khoor, Crh!"),
    "translate_chars": (["cabbage", [("a", "4"), ("b", "8")]], "c4884ge"),
    "is_subsequence": (["ace", "abcde"], True),
    "hamming_distance": (["karolin", "kathrin"], 3),
    "wrap_text": (["the quick brown fox jumps", 10], ["the quick", "brown fox", "jumps"]),
    "is_valid_identifier": (["_count2"], True),
    "int_to_roman": ([1994], "MCMXCIV"),
    "roman_to_int": (["XIV"], 14),
    # lists
    "insert_at": ([[1, 2, 4], 2, 3], [1, 2, 3, 4]),
    "remove_first_match": ([[5, 3, 5, 1], 5], [3, 5, 1]),
    "replace_at": ([[4, 5, 6], 1, 9], [4, 9, 6]),
    "replace_value": ([[1, 2, 1, 3], 1, 7], [7, 2, 7, 3]),
    "swap_items": ([[10, 20, 30], 0, 2], [30, 20, 10]),
    "repeat_value": ([5, 3], [5, 5, 5]),
    "index_of": ([[4, 7, 9, 7], 7], 1),
    "last_index_of": ([[4, 7, 9, 7], 7], 3),
    "count_above": ([[1, 5, 8, 5, 9], 5], 2),
    "index_of_min": ([[4, 1, 3, 1]], 1),
    "variance": ([[2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]], 4.0),
    "weighted_average": ([[80.0, 90.0], [1.0, 3.0]], 87.5),
    "keep_even": ([[3, 4, 7, 10, 0]], [4, 10, 0]),
    "add_lists": ([[1, 2, 3], [10, 20, 30]], [11, 22, 33]),
    "dot_product": ([[1, 2, 3], [4, 5, 6]], 32),
    "interleave_lists": ([[1, 3, 5, 6], [2, 4]], [1, 2, 3, 4, 5, 6]),
    "word_lengths": ([["a", "tree", ""]], [1, 4, 0]),
    "count_occurrences_of_each": ([["red", "blue", "red"]], [("red", 2), ("blue", 1)]),
    "invert_dict": ([[("one", 1), ("two", 2)]], [(1, "one"), (2, "two")]),
    "add_counts": ([[("a", 1), ("b", 2)], [("b", 3), ("c", 4)]], [("a", 1), ("b", 5), ("c", 4)]),
    "set_add": ([[3, 1], 2], [3, 1, 2]),
    "set_union": ([[1, 2, 3], [3, 4]], [1, 2, 3, 4]),
    "set_intersection": ([[1, 2, 3], [3, 2, 5]], [2, 3]),
    "set_difference": ([[1, 2, 3], [3, 4]], [1, 2]),
    "symmetric_difference": ([[1, 2, 3], [3, 4]], [1, 2, 4]),
    "are_disjoint": ([[1, 2], [3, 4]], True),
    # truth
    "is_valid_triangle": ([3, 4, 5], True),
    # pairs
    "point_distance": ([(1.0, 1.0), (4.0, 5.0)], 5.0),
    "manhattan_distance": ([(1, 2), (4, -2)], 7),
    "midpoint": ([(0.0, 2.0), (3.0, 4.0)], (1.5, 3.0)),
    "compare_pairs": ([(2, 5), (2, 3)], 1),
    "intervals_overlap": ([(1, 5), (5, 9)], True),
}
