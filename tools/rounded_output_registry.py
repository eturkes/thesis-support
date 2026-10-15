"""Fixed whole-call rounded-output types; no R/native/full-GF-04 proof credit."""

ROUNDED_OUTPUT_TYPES = {'GeneFunnel.RoundedOutput.validate_iff': 'forall (i : GeneFunnel.RoundedOutput.Input), '
                                          'GeneFunnel.RoundedOutput.validate i = true <-> '
                                          'GeneFunnel.RoundedOutput.ValidInput i',
 'GeneFunnel.RoundedOutput.reports_iff': 'forall (i : GeneFunnel.RoundedOutput.Input) (cells : List '
                                         '(GeneFunnel.Observation.Identifier × List '
                                         'GeneFunnel.Observation.CellReport)), '
                                         'GeneFunnel.RoundedOutput.reports i = some cells <-> '
                                         'GeneFunnel.RoundedOutput.Reports GeneFunnel.Rounding.round i cells',
 'GeneFunnel.RoundedOutput.run_result_iff': 'forall (i : GeneFunnel.RoundedOutput.Input) (result : Except '
                                            'Unit GeneFunnel.Observation.Output), '
                                            'GeneFunnel.RoundedOutput.run i = result <-> '
                                            'GeneFunnel.RoundedOutput.Result GeneFunnel.Rounding.round i '
                                            'result',
 'GeneFunnel.RoundedOutput.output_shape': 'forall (i : GeneFunnel.RoundedOutput.Input) (cells : List '
                                          '(GeneFunnel.Observation.Identifier × List '
                                          'GeneFunnel.Observation.CellReport)), '
                                          'GeneFunnel.RoundedOutput.reports i = some cells -> cells.map '
                                          'Prod.fst = (GeneFunnel.Observation.retained i.rows '
                                          'i.geneSets).map GeneFunnel.Observation.GeneSet.name /\\ (forall '
                                          'row, List.Mem row cells -> row.2.length = i.sampleCount)',
 'GeneFunnel.RoundedOutput.reported_score_bounds': 'forall (i : GeneFunnel.RoundedOutput.Input) (cells : '
                                                   'List (GeneFunnel.Observation.Identifier × List '
                                                   'GeneFunnel.Observation.CellReport)) (g : '
                                                   'GeneFunnel.Observation.GeneSet) (row : '
                                                   'GeneFunnel.Observation.Identifier × List '
                                                   'GeneFunnel.Observation.CellReport) (sample : Nat) '
                                                   '(report : GeneFunnel.Observation.CellReport) (value : '
                                                   'Rat), GeneFunnel.RoundedOutput.ValidInput i -> '
                                                   'GeneFunnel.RoundedOutput.reports i = some cells -> '
                                                   'List.Mem (g, row) ((GeneFunnel.Observation.retained '
                                                   'i.rows i.geneSets).zip cells) -> List.Mem (sample, '
                                                   'report) ((List.range i.sampleCount).zip row.2) -> '
                                                   'report.score = some value -> 0 <= value /\\ value <= '
                                                   '(GeneFunnel.Observation.observations i.rows g.members '
                                                   'sample).sum'}
