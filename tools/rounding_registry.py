"""Fixed executable nearest-even rounding types; no R/full-GF-04 proof credit."""
ROUNDING_TYPES = {
    "GeneFunnel.Rounding.word_even_iff":
        "forall (word : GeneFunnel.Binary64Encoding.Word) (fields : GeneFunnel.Binary64Encoding.Fields), "
        "GeneFunnel.Binary64Encoding.Encodes word fields -> "
        "(word.val % 2 = 0 <-> fields.fraction.val % 2 = 0)",
    "GeneFunnel.Rounding.roundWord_correct":
        "forall (x : Rat), GeneFunnel.LocalRounding.Operand x -> "
        "exists word : GeneFunnel.Binary64Encoding.Word, "
        "GeneFunnel.Rounding.roundWord x = some word /\\ GeneFunnel.Rounding.Correct x word",
    "GeneFunnel.Rounding.round_none_iff":
        "forall (x : Rat), GeneFunnel.Rounding.round x = none <-> "
        "Not (GeneFunnel.LocalRounding.Operand x)",
    "GeneFunnel.Rounding.nearest_on":
        "GeneFunnel.LocalRounding.NearestOn GeneFunnel.Rounding.round",
    "GeneFunnel.Rounding.round_fixed":
        "forall (x : Rat), GeneFunnel.LocalRounding.Operand x -> "
        "GeneFunnel.Binary64.Representable x -> GeneFunnel.Rounding.round x = some x",
    "GeneFunnel.Rounding.threshold_safe":
        "forall (declared minimum : Nat) (cutoff : Rat), "
        "0 < declared -> declared <= 2147483647 -> minimum <= 2147483647 -> "
        "0 <= cutoff -> cutoff <= 1 -> GeneFunnel.Binary64.Representable cutoff -> "
        "exists required : Nat, "
        "GeneFunnel.LocalRounding.threshold GeneFunnel.Rounding.round declared minimum cutoff = some required /\\ "
        "required <= max minimum declared",
    "GeneFunnel.Rounding.threshold_refines":
        "forall (word : GeneFunnel.Binary64Encoding.Word) (declared minimum observed : Nat) (cutoff : Rat), "
        "GeneFunnel.Binary64Encoding.decode word = some cutoff -> "
        "0 < declared -> declared <= 2147483647 -> minimum <= 2147483647 -> "
        "0 <= cutoff -> cutoff <= 1 -> observed <= declared -> "
        "((exists required : Nat, "
        "GeneFunnel.LocalRounding.threshold GeneFunnel.Rounding.round declared minimum cutoff = some required /\\ "
        "required <= observed) <-> "
        "GeneFunnel.LocalRounding.Accepted GeneFunnel.Rounding.round declared minimum cutoff observed)",
}
