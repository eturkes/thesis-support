"""Fixed word-decoding types; no R memory, concrete rounding, or full GF-04 proof credit."""
ENCODING_TYPES = {
    "GeneFunnel.Binary64Encoding.unpack_pack":
        "forall (fields : GeneFunnel.Binary64Encoding.Fields), "
        "GeneFunnel.Binary64Encoding.unpack (GeneFunnel.Binary64Encoding.pack fields) = fields",
    "GeneFunnel.Binary64Encoding.pack_unpack":
        "forall (word : GeneFunnel.Binary64Encoding.Word), "
        "GeneFunnel.Binary64Encoding.pack (GeneFunnel.Binary64Encoding.unpack word) = word",
    "GeneFunnel.Binary64Encoding.decode_iff":
        "forall (word : GeneFunnel.Binary64Encoding.Word) (x : Rat), "
        "GeneFunnel.Binary64Encoding.decode word = some x <-> "
        "GeneFunnel.Binary64Encoding.FiniteValue word x",
    "GeneFunnel.Binary64Encoding.decode_none_iff":
        "forall (word : GeneFunnel.Binary64Encoding.Word), "
        "GeneFunnel.Binary64Encoding.decode word = none <-> "
        "(GeneFunnel.Binary64Encoding.unpack word).exponent.val = 2047",
    "GeneFunnel.Binary64Encoding.representable_iff":
        "forall (x : Rat), GeneFunnel.Binary64.Representable x <-> "
        "exists word : GeneFunnel.Binary64Encoding.Word, "
        "GeneFunnel.Binary64Encoding.decode word = some x",
    "GeneFunnel.Binary64Encoding.decoded_threshold_refines":
        "forall (word : GeneFunnel.Binary64Encoding.Word) (round : Rat -> Rat) "
        "(declared minimum observed : Nat) (cutoff : Rat), "
        "GeneFunnel.Binary64Encoding.decode word = some cutoff -> "
        "GeneFunnel.Binary64.Nearest round -> 0 < declared -> declared <= 2147483647 -> "
        "0 <= cutoff -> cutoff <= 1 -> observed <= declared -> "
        "(GeneFunnel.Coverage.threshold round declared minimum "
        "(Nat.floor (round (cutoff * declared))) cutoff <= observed <-> "
        "GeneFunnel.Coverage.Accepted round declared minimum cutoff observed)",
}
