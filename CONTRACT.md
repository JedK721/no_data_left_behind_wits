# Notebook → dashboard contract (v1)

The dashboard reads **only** `artifacts/`, written by the notebook's last cell (`notebook/cells/EXPORT_dashboard.py`).
Change model code freely. Only the **variable names below** need to stay the same (or update the EXPORT cell to match).
If a variable is missing, its block is marked `pending` in `manifest.json` and that dashboard view shows "waiting for the notebook".

| Notebook variable(s) | Model | Artifact file(s) | Dashboard view |
|---|---|---|---|
| `data["universities"]`, `data["SCAD_South_Africa_Events"]`, `data["dated_events"]`, `data["location_reference"]` | reference | `universities`, `scad_events_real`, `dated_events_real`, `campuses` | map, university pages |
| `model_df`, `is_train`, `SPLIT_DATE`, `escalation_predictions`, `hawkes_events` | 0, 2A, 1C | `protests_yearly`, `protests_test` | Watch (red pins, alerts) |
| `forecasts`, `observed_counts`, `observed_destructive`, `test_days`, `HAWKES_T0`, `UNIVERSITIES`, `HAWKES_BETA`, `hawkes_profile`, `clustering_table`, `sensitivity`, `hawkes_comparison`, `early_warning_table` | 1A–1D | `hawkes_daily`, `hawkes_*`, `early_warning_scores` | Watch map + heat, Spread, University |
| `structure_table`, `event_study_curves`, `offsets`, `event_study_table`, `reversal_table`, `directional`, `same_destructive_ratio`, `forward_gain`, `reversed_gain` | 1E–1F | `linkage_structures`, `event_study_*`, `time_reversal` | Spread |
| `escalation_table`, `driver_table`, `shap_importance`, `driver_model`, `escalation_test`, `DRIVER_COLUMNS`, `ESCALATION_CATEGORICAL`, `DRIVER_NUMERIC` | 2A–2B | `escalation_*`, `escalation_driver_model.joblib` | What-if ① |
| `university_table`, `variance_share`, `odds_table` | 3 | `university_losses`, `university_variance_share`, `damage_odds` | University |
| `protest_network`, `NODE_STATES`, `bn_df`, `cost_per_damage_level`, `protests_per_year_national`, `combined_support`, `scenario_table`, `src_table` | 4 | `bn_*` | What-if ② |
| `body_losses`, `recent_level`, `dispersion_k`, `TAIL_QUANTILE`, `tail_threshold`, `gpd_shape`, `gpd_scale`, `credibility_k`, `credibility_z`, `tail_factor`, `real_large_logs`, `synthetic_log_mean`, `SIMULATED_YEARS`, `mediation_multiplier`, `risk_table`, `real_episodes`, `backtest_table`, `sensitivity_table` | 5, 5B | `actuarial_*`, `real_episodes` | What-if ③ |
| `price_table`, `comparison` | 5C, 5D | `risk_price`, `risk_price_engagement` | University |
| `race_table`, `scaling_table` | 6 | `quantum_*` | Models |
| `model_summary` | 7 | `model_summary` | Models |
| `week_forecast`, `week_seasonal`, `week_observed`, `week_ahead_table`, `week_calibration`, `destructive_share` | 1G | `hawkes_week`, `week_ahead_scores`, `week_calibration`, `university_destructive_share` | Early warning watchlist |
| `ct_griev`, `pi_enriched`, `class_summary`, `claims_by_cat`, `rec_df`, `summary_by_damage`, `recovery_by_alt`, `overall_awareness`, `camp_grp` (Figures 11–15 cells) | evidence | `fig11_*` … `fig15_*`, `academic_impact`, `recovery_by_online`, `university_impact` | Why protests turn destructive, Damage and recovery, Playbook, Costs |
| `grievance_signals`, `signal_table`, `word_weights`, `SIGNAL_MODEL`, `TEXT_HELPS`, `WARNING_DAYS` | 8 | `grievance_signals`, `grievance_signal_*` | Watch feed |
| `MODEL_FIGS` / `FIGS` (*.png) | all | `figures/` | Models gallery |

## Key columns the pages rely on
- `hawkes_daily`: `date, university_id, expected_hawkes, expected_seasonal, observed, observed_destructive`
- `protests_test`: `event_id, event_start_date, university_id, primary_grievance, event_type, destructive, escalation_risk`
- `grievance_signals`: `grievance_id, date_reported, university_id, campus_name, category, reporting_channel, grievance_description, previous_reports_count, risk, flagged, protest_event_id, protest_start, protest_destructive, days_to_protest, protest_within_window`
- `universities`: `university_id, name, province, lat_approx, lon_approx`

Bump `CONTRACT_VERSION` in the EXPORT cell (and `SUPPORTED_CONTRACT` in `app/lib/artifacts.py`) only when a file or column above is renamed.

## Library versions
The dashboard loads the fitted MODEL 2B pipeline with joblib, so its scikit-learn must match the notebook's.
`requirements.txt` pins pandas to Colab's 2.2.3: pandas 3 breaks the notebook's CLEAN 9 and MODEL 2A cells.
