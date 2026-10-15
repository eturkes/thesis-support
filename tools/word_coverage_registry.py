"""Fixed validated word-coverage types; no R execution or full GF-04 proof credit."""
WORD_COVERAGE_TYPES = {
    "GeneFunnel.WordCoverage.decodeParameters_iff":
        "forall (minimumWord cutoffWord : GeneFunnel.Binary64Encoding.Word) (minimum : Nat) (cutoff : Rat), "
        "GeneFunnel.WordCoverage.decodeParameters minimumWord cutoffWord = some (minimum, cutoff) <-> "
        "GeneFunnel.WordCoverage.Parameters minimumWord cutoffWord minimum cutoff",
    "GeneFunnel.WordCoverage.threshold_safe":
        "forall (declared : Nat) (minimumWord cutoffWord : GeneFunnel.Binary64Encoding.Word), "
        "GeneFunnel.WordCoverage.Valid declared minimumWord cutoffWord -> "
        "exists required : Nat, GeneFunnel.WordCoverage.threshold declared minimumWord cutoffWord = some required /\\ "
        "required <= 2147483647",
    "GeneFunnel.WordCoverage.threshold_none_iff":
        "forall (declared : Nat) (minimumWord cutoffWord : GeneFunnel.Binary64Encoding.Word), "
        "GeneFunnel.WordCoverage.threshold declared minimumWord cutoffWord = none <-> "
        "Not (GeneFunnel.WordCoverage.Valid declared minimumWord cutoffWord)",
    "GeneFunnel.WordCoverage.accepts_true_iff":
        "forall (declared : Nat) (minimumWord cutoffWord : GeneFunnel.Binary64Encoding.Word) (observed : Nat), "
        "GeneFunnel.WordCoverage.accepts declared minimumWord cutoffWord observed = some true <-> "
        "GeneFunnel.WordCoverage.Accepted GeneFunnel.Rounding.round declared minimumWord cutoffWord observed",
    "GeneFunnel.WordCoverage.accepts_false_iff":
        "forall (declared : Nat) (minimumWord cutoffWord : GeneFunnel.Binary64Encoding.Word) (observed : Nat), "
        "GeneFunnel.WordCoverage.accepts declared minimumWord cutoffWord observed = some false <-> "
        "GeneFunnel.WordCoverage.Valid declared minimumWord cutoffWord /\\ observed <= declared /\\ "
        "Not (GeneFunnel.WordCoverage.Accepted GeneFunnel.Rounding.round declared minimumWord cutoffWord observed)",
    "GeneFunnel.WordCoverage.accepts_none_iff":
        "forall (declared : Nat) (minimumWord cutoffWord : GeneFunnel.Binary64Encoding.Word) (observed : Nat), "
        "GeneFunnel.WordCoverage.accepts declared minimumWord cutoffWord observed = none <-> "
        "Not (GeneFunnel.WordCoverage.Valid declared minimumWord cutoffWord) \\/ declared < observed",
}
