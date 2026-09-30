"""Fixed GF-03 public theorem contracts, independent of mutable proof sources."""

GF03_TYPES = {
    "GeneFunnel.Claims.declared_first_occurrences":
        "forall (members : List GeneFunnel.Observation.Identifier) (head : GeneFunnel.Observation.Identifier), "
        "(GeneFunnel.Observation.declared members).Nodup /\\ "
        "(GeneFunnel.Observation.declared members).Sublist members /\\ "
        "(forall name, name ∈ GeneFunnel.Observation.declared members <-> name ∈ members) /\\ "
        "GeneFunnel.Observation.declared (head :: members) = head :: "
        "GeneFunnel.Observation.declared (members.filter (fun name => !(name == head)))",
    "GeneFunnel.Claims.exact_member_matching":
        "forall (rows : List GeneFunnel.Observation.Row) (members : List GeneFunnel.Observation.Identifier) "
        "(row : GeneFunnel.Observation.Row), row ∈ GeneFunnel.Impl.Observation.matched rows members <-> "
        "exists name, name ∈ members /\\ rows.find? (fun r => r.name == name) = some row",
    "GeneFunnel.Claims.observation_selection":
        "forall (rows : List GeneFunnel.Observation.Row) (members : List GeneFunnel.Observation.Identifier) "
        "(sample : Nat), GeneFunnel.Impl.Observation.observations rows members sample = "
        "GeneFunnel.Observation.observations rows members sample",
    "GeneFunnel.Claims.missing_zero_distinction":
        "forall (x : Rat) (sample : Nat), (GeneFunnel.Observation.Value.finite x).observed = some x /\\ "
        "GeneFunnel.Observation.Value.na.observed = none /\\ GeneFunnel.Observation.Value.nan.observed = none /\\ "
        "(GeneFunnel.Observation.sparseValue none).observed = some 0 /\\ "
        "(forall v, (GeneFunnel.Observation.sparseValue (some v)).observed = v.observed) /\\ "
        "((none : Option GeneFunnel.Observation.Row).bind "
        "(fun row => (row.cells[sample]?).bind GeneFunnel.Observation.Value.observed)) = none",
    "GeneFunnel.Claims.observation_count_bounds":
        "forall (rows : List GeneFunnel.Observation.Row) (members : List GeneFunnel.Observation.Identifier) "
        "(sample : Nat), (GeneFunnel.Impl.Observation.observations rows members sample).length <= "
        "(GeneFunnel.Impl.Observation.matched rows members).length /\\ "
        "(GeneFunnel.Impl.Observation.matched rows members).length <= "
        "(GeneFunnel.Observation.declared members).length",
    "GeneFunnel.Claims.retention_order":
        "forall (rows : List GeneFunnel.Observation.Row) (sets : List GeneFunnel.Observation.GeneSet), "
        "(GeneFunnel.Impl.Observation.retained rows sets).Sublist sets /\\ "
        "(forall g, g ∈ GeneFunnel.Impl.Observation.retained rows sets <-> "
        "g ∈ sets /\\ 2 <= (GeneFunnel.Impl.Observation.matched rows g.members).length)",
    "GeneFunnel.Claims.coverage_acceptance":
        "forall (p : GeneFunnel.Observation.Policy) (rows : List GeneFunnel.Observation.Row) "
        "(members : List GeneFunnel.Observation.Identifier) (sample : Nat), "
        "(GeneFunnel.Impl.Observation.cellScore p rows members sample).isSome = true <-> "
        "GeneFunnel.Observation.Accepted p (GeneFunnel.Observation.declared members).length "
        "(GeneFunnel.Impl.Observation.observations rows members sample).length",
    "GeneFunnel.Claims.selected_admissible":
        "forall (i : GeneFunnel.Observation.Input) (members : List GeneFunnel.Observation.Identifier) "
        "(sample : Nat), GeneFunnel.Observation.ValidInput i -> "
        "(GeneFunnel.Impl.Observation.cellScore i.policy i.rows members sample).isSome = true -> "
        "GeneFunnel.Spec.Admissible (GeneFunnel.Impl.Observation.observations i.rows members sample)",
    "GeneFunnel.Claims.policy_score_eq_spec":
        "forall (i : GeneFunnel.Observation.Input) (members : List GeneFunnel.Observation.Identifier) "
        "(sample : Nat), GeneFunnel.Observation.ValidInput i -> "
        "GeneFunnel.Impl.Observation.cellScore i.policy i.rows members sample = "
        "GeneFunnel.Observation.cellScore i.policy i.rows members sample",
    "GeneFunnel.Claims.validation_iff":
        "forall (i : GeneFunnel.Observation.Input), GeneFunnel.Impl.Observation.validate i = true <-> "
        "GeneFunnel.Observation.ValidInput i",
    "GeneFunnel.Claims.invalid_input_rejected":
        "forall (i : GeneFunnel.Observation.Input), GeneFunnel.Impl.Observation.run i = .error () <-> "
        "¬ GeneFunnel.Observation.ValidInput i",
    "GeneFunnel.Claims.valid_input_output":
        "forall (i : GeneFunnel.Observation.Input), GeneFunnel.Observation.ValidInput i -> "
        "GeneFunnel.Impl.Observation.run i = .ok (GeneFunnel.Observation.output i)",
    "GeneFunnel.Claims.cell_locality":
        "forall (p : GeneFunnel.Observation.Policy) (left right : List GeneFunnel.Observation.Row) "
        "(members : List GeneFunnel.Observation.Identifier) (sample : Nat), "
        "(forall name, name ∈ members -> "
        "(left.find? (fun r => r.name == name)).bind (fun r => r.cells[sample]?) = "
        "(right.find? (fun r => r.name == name)).bind (fun r => r.cells[sample]?)) -> "
        "GeneFunnel.Impl.Observation.cellScore p left members sample = "
        "GeneFunnel.Impl.Observation.cellScore p right members sample",
    "GeneFunnel.Claims.stricter_policy_masks_only":
        "forall (lo hi : GeneFunnel.Observation.Policy) (rows : List GeneFunnel.Observation.Row) "
        "(members : List GeneFunnel.Observation.Identifier) (sample : Nat), "
        "GeneFunnel.Observation.ValidPolicy lo -> GeneFunnel.Observation.ValidPolicy hi -> "
        "lo.minObserved.number <= hi.minObserved.number -> lo.minCoverage.number <= hi.minCoverage.number -> "
        "forall (score : Rat), GeneFunnel.Impl.Observation.cellScore hi rows members sample = some score -> "
        "GeneFunnel.Impl.Observation.cellScore lo rows members sample = some score",
}
