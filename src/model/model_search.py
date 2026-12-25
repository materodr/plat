"""The search of the model lists, tolerant to small typing errors.

A model is a tuple (file name, relative path); the path is "" when the
model isn't in the folder.
"""

# LLFR-00109: these characters don't count in the names and the paths.
SEPARATOR_TABLE_DICT = str.maketrans("", "", "_-./\\ ")
# LLFR-00113: one error for every full 4 characters of a search word.
CHARACTERS_PER_ERROR_I = 4


def simplified(text_str: str) -> str:
    """Drop what the search ignores (LLFR-00108, LLFR-00109).

    Inputs:
        text_str: a search word, a file name or a path.
    Outputs: the text in lowercase letters, without separators.
    """
    return text_str.lower().translate(SEPARATOR_TABLE_DICT)


def search_models(model_list: list, typed_str: str) -> list:
    """Find the models that match what the user typed.

    Inputs:
        model_list: the models.
        typed_str: the text of the search box.
    Outputs: the models that match, those whose file name starts with the
        first search word before the others (LLFR-00114). All of them
        when the text has no search word (LLFR-00105).
    """
    # LLFR-00110: the words are split at the spaces.
    word_list = [word_str for word_str in map(simplified, typed_str.split())
                 if word_str]
    if not word_list:
        return list(model_list)
    # LLFR-00107: the path ends with the file name, so it is enough.
    text_list = [simplified(path_str or name_str)
                 for name_str, path_str in model_list]
    # LLFR-00113: typing errors count only when nothing matches exactly.
    for matches in (contains, contains_almost):
        # LLFR-00111, LLFR-00112: every word, in any order and place.
        found_list = [
            model_tuple
            for model_tuple, text_str in zip(model_list, text_list)
            if all(matches(word_str, text_str) for word_str in word_list)]
        if found_list:
            break
    return sorted(found_list, key=lambda model_tuple: not simplified(
        model_tuple[0]).startswith(word_list[0]))


def contains(word_str: str, text_str: str) -> bool:
    """Tell whether a word is part of a text (LLFR-00112).

    Inputs:
        word_str, text_str: simplified texts.
    Outputs: True when the word appears anywhere in the text.
    """
    return word_str in text_str


def contains_almost(word_str: str, text_str: str) -> bool:
    """Tell whether a part of a text is almost a word (LLFR-00113).

    It is the algorithm of Myers (1999): each bit of an integer stands
    for one character of the word, so a whole column of the table of
    edit distances is updated at once and long lists stay fast.

    Inputs:
        word_str, text_str: simplified texts; the word isn't empty.
    Outputs: True when a part of the text differs from the word by at
        most one wrong, missing or extra character for every full 4
        characters of the word.
    """
    allowed_i = len(word_str) // CHARACTERS_PER_ERROR_I
    if allowed_i == 0:
        return contains(word_str, text_str)
    place_dict = {}
    for place_i, character_str in enumerate(word_str):
        place_dict[character_str] = (place_dict.get(character_str, 0)
                                     | 1 << place_i)
    all_bits_i = (1 << len(word_str)) - 1
    last_bit_i = 1 << (len(word_str) - 1)
    increase_i, decrease_i = all_bits_i, 0
    distance_i = len(word_str)
    for character_str in text_str:
        equal_i = place_dict.get(character_str, 0)
        vertical_i = equal_i | decrease_i
        horizontal_i = (((equal_i & increase_i) + increase_i)
                        ^ increase_i) | equal_i
        up_i = decrease_i | ~(horizontal_i | increase_i) & all_bits_i
        down_i = increase_i & horizontal_i
        if up_i & last_bit_i:
            distance_i += 1
        elif down_i & last_bit_i:
            distance_i -= 1
        up_i <<= 1
        down_i <<= 1
        increase_i = (down_i | ~(vertical_i | up_i)) & all_bits_i
        decrease_i = up_i & vertical_i & all_bits_i
        if distance_i <= allowed_i:
            return True
    return False
