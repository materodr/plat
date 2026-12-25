"""Tests of the search of the model lists (HLFR-00054)."""

import random
import unittest

from tests.support import covers

from model.model_search import contains_almost, search_models


def edit_distance_matches(word_str: str, text_str: str) -> bool:
    """Do the work of contains_almost with the plain table.

    Inputs:
        word_str, text_str: simplified texts.
    Outputs: the expected result.
    """
    row_list = list(range(len(word_str) + 1))
    best_i = row_list[-1]
    for character_str in text_str:
        new_list = [0]
        for place_i, expected_str in enumerate(word_str):
            new_list.append(min(
                row_list[place_i] + (character_str != expected_str),
                row_list[place_i + 1] + 1, new_list[place_i] + 1))
        row_list = new_list
        best_i = min(best_i, row_list[-1])
    return best_i <= len(word_str) // 4


class ModelSearchTest(unittest.TestCase):
    """Search a few names like those of the GTM models."""

    MODEL_LIST = [("plm_lc1_flap15_alt2000.mat", "one/plm_lc1_flap15_alt2000"
                   ".mat"),
                  ("plm_lc1_flap0_alt5000.mat", "two/plm_lc1_flap0_alt5000"
                   ".mat"),
                  ("plm_lc2_flap15_alt800.mat", "")]

    def found(self, typed_str: str) -> list:
        """Return the positions of the models that match.

        Inputs:
            typed_str: the text of the search box.
        Outputs: the positions, in the order of the result.
        """
        return [self.MODEL_LIST.index(model_tuple) for model_tuple
                in search_models(self.MODEL_LIST, typed_str)]

    @covers("LLFR-00105", "LLFR-00107", "LLFR-00108", "LLFR-00109",
            "LLFR-00110", "LLFR-00111", "LLFR-00112")
    def test_exact_words(self) -> None:
        """Words match anywhere, in any order, without separators.

        Inputs: none.
        Outputs: none.
        """
        for typed_str, expected_list in (
                ("", [0, 1, 2]), ("   ", [0, 1, 2]), ("flap15", [0, 2]),
                ("2000 lc1", [0]), ("LC2", [2]), ("lc1_flap-15", [0]),
                ("two", [1]), ("one/plm", [0]), ("zz", []),
                ("lc1 zz", [])):
            with self.subTest(typed=typed_str):
                self.assertEqual(self.found(typed_str), expected_list)

    @covers("LLFR-00113")
    def test_typing_errors(self) -> None:
        """Errors count only for long words and without exact matches.

        Inputs: none.
        Outputs: none.
        """
        self.assertEqual(self.found("alt2000"), [0])
        self.assertEqual(self.found("alt2x00"), [0])
        self.assertEqual(self.found("flp15"), [0, 2])
        self.assertEqual(self.found("lc9"), [])

    @covers("LLFR-00113")
    def test_the_fast_algorithm_gives_the_edit_distance(self) -> None:
        """It agrees with the plain table on random texts.

        Inputs: none.
        Outputs: none.
        """
        generator = random.Random(1)
        for _ in range(3000):
            word_str = "".join(generator.choices(
                "abc", k=generator.randint(4, 13)))
            text_str = "".join(generator.choices(
                "abc", k=generator.randint(0, 25)))
            self.assertEqual(contains_almost(word_str, text_str),
                             edit_distance_matches(word_str, text_str),
                             (word_str, text_str))

    @covers("LLFR-00114")
    def test_names_that_start_with_the_word_come_first(self) -> None:
        """The other matches follow, in their order.

        Inputs: none.
        Outputs: none.
        """
        model_list = [("plm_a.mat", "b/plm_a.mat"), ("b.mat", "b.mat"),
                      ("plm_b.mat", "plm_b.mat")]
        self.assertEqual([name_str for name_str, _
                          in search_models(model_list, "b")],
                         ["b.mat", "plm_a.mat", "plm_b.mat"])


if __name__ == "__main__":
    unittest.main()
