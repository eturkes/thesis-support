"""Fixed executable binary64 neighbor-search types; no R/full-GF-04 proof credit."""
NEIGHBOR_TYPES = {
    "GeneFunnel.Neighbors.rank_strictMono":
        "StrictMono GeneFunnel.Neighbors.rankValue",
    "GeneFunnel.Neighbors.decode_rank":
        "forall (n : Nat), n < 2047 * 2 ^ 52 -> "
        "GeneFunnel.Binary64Encoding.decode (GeneFunnel.Neighbors.rankWord n) = "
        "some (GeneFunnel.Neighbors.rankValue n)",
    "GeneFunnel.Neighbors.search_correct":
        "forall (x : Rat) (fuel lo hi : Nat), lo < hi -> hi - lo <= 2 ^ fuel -> "
        "GeneFunnel.Neighbors.rankValue lo <= x -> x < GeneFunnel.Neighbors.rankValue hi -> "
        "lo <= GeneFunnel.Neighbors.search x fuel lo hi /\\ "
        "GeneFunnel.Neighbors.search x fuel lo hi < hi /\\ "
        "GeneFunnel.Neighbors.rankValue (GeneFunnel.Neighbors.search x fuel lo hi) <= x /\\ "
        "x < GeneFunnel.Neighbors.rankValue (GeneFunnel.Neighbors.search x fuel lo hi + 1)",
    "GeneFunnel.Neighbors.neighbors_correct":
        "forall (x : Rat), GeneFunnel.Neighbors.Supported x -> "
        "exists lower upper : GeneFunnel.Binary64Encoding.Word, "
        "GeneFunnel.Neighbors.neighbors x = some (lower, upper) /\\ "
        "GeneFunnel.Neighbors.NeighborPair x lower upper",
    "GeneFunnel.Neighbors.neighbors_none_iff":
        "forall (x : Rat), GeneFunnel.Neighbors.neighbors x = none <-> "
        "Not (GeneFunnel.Neighbors.Supported x)",
    "GeneFunnel.Neighbors.nearest_of_bracket":
        "forall (x lower upper y : Rat), GeneFunnel.Neighbors.Bracket x lower upper -> "
        "(y = lower \\/ y = upper) -> |y - x| <= |lower - x| -> |y - x| <= |upper - x| -> "
        "GeneFunnel.Binary64.Representable y /\\ forall z : Rat, "
        "GeneFunnel.Binary64.Representable z -> |y - x| <= |z - x|",
}
