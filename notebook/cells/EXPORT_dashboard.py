# EXPORT — Dashboard artifacts: write every model output the Streamlit dashboard reads into one folder
# Paste this as the LAST cell. Re-run it whenever the notebook changes, then copy the folder (or the zip) into the
# dashboard repo as  artifacts/ . The dashboard reads ONLY this folder; it never retrains or hard-codes a number.
# Each block is independent: if a model has not been run yet, its block is skipped and marked "pending" in the manifest.
import json, shutil, datetime, platform, traceback, joblib, sklearn

ARTIFACTS = "/content/artifacts" if "google.colab" in sys.modules else "artifacts"
CONTRACT_VERSION = 1                                     # bump only if file names / columns change (see CONTRACT.md in the dashboard repo)
shutil.rmtree(ARTIFACTS, ignore_errors=True)
os.makedirs(f"{ARTIFACTS}/figures", exist_ok=True)
export_status, headline = {}, {}

def save_frame(frame, name, index=True):
    frame = frame.reset_index() if index else frame.copy()
    frame.columns = [" / ".join(map(str, c)) if isinstance(c, tuple) else str(c) for c in frame.columns]
    for column in frame.columns:                                         # parquet needs one type per column
        if frame[column].dtype == object:
            frame[column] = frame[column].map(lambda v: v if v is None or isinstance(v, str) else str(v))
    frame.to_parquet(f"{ARTIFACTS}/{name}.parquet", index=False)

def save_json(obj, name):
    with open(f"{ARTIFACTS}/{name}.json", "w") as handle:
        json.dump(obj, handle, indent=1, default=lambda v: v.item() if hasattr(v, "item") else str(v))

def export_block(name, block):
    try:
        block()
        export_status[name] = "ok"
    except (NameError, KeyError, AttributeError) as error:            # model not run yet / renamed variable
        export_status[name] = f"pending: {type(error).__name__}: {error}"
    except Exception as error:
        export_status[name] = f"error: {type(error).__name__}: {error}"
        traceback.print_exc()

# ---- Reference data: universities (map points), province of each, real SCAD protests, real national trigger dates ----
def block_reference():
    unis = data["universities"].copy()
    unis["university_id"] = unis["university_id"].astype(str)
    save_frame(unis[[c for c in ["university_id", "name", "institution_type", "province", "main_town", "historically_disadvantaged",
                                 "lat_approx", "lon_approx"] if c in unis.columns]], "universities", index=False)
    scad = data["SCAD_South_Africa_Events"].copy()
    keep = [c for c in ["eventid", "anchor_date", "startdate", "styr", "year", "etype", "npart", "ndeath", "issuenote", "elocal",
                        "latitude", "longitude", "location_precision", "education_candidate_flag"] if c in scad.columns]
    save_frame(scad[keep], "scad_events_real", index=False)
    save_frame(data["dated_events"], "dated_events_real", index=False)
    campuses = data["location_reference"][["campus_id", "university_id", "university_name", "campus_name", "location_type", "province"]]
    save_frame(campuses.drop_duplicates("campus_id"), "campuses", index=False)
export_block("reference", block_reference)

# ---- Real protest episodes and national triggers (the #FeesMustFall wave figure) ----
def block_episodes():
    ep = data[EP_KEY].copy()
    ep["exact_date"] = is_exact(ep) if "is_exact" in globals() else True
    keep = [c for c in ["episode_id", "university_id", "province", "onset", "destructive", "exact_date", "outcome", "description"]
            if c in ep.columns]
    save_frame(ep[keep].dropna(subset=["onset"]), "episodes_real", index=False)
    trig = data[TRIG_KEY]
    trig = trig[trig["scope"].eq("national")] if "scope" in trig.columns else trig
    save_frame(trig[[c for c in ["date", "event_type", "description", "scope"] if c in trig.columns]].sort_values("date"),
               "national_triggers", index=False)
    if "ZOOM_START" in globals():
        headline.update(fmf_start=str(pd.Timestamp(ZOOM_START).date()), fmf_end=str(pd.Timestamp(ZOOM_END).date()))
export_block("episodes", block_episodes)

# ---- Protests: yearly counts by university (map over time) + every test-period protest with its model scores ----
def block_protests():
    yearly = (model_df.assign(year=model_df["event_start_date"].dt.year, university_id=model_df["university_id"].astype(str))
              .groupby(["year", "university_id", "province"]).agg(protests=("event_id", "size"), destructive=("destructive", "sum"),
                                                                  insured_loss=("outcome_assessed_loss_amount", "sum")).reset_index())
    save_frame(yearly, "protests_yearly", index=False)
    test = model_df.loc[~is_train.to_numpy(), ["event_id", "event_start_date", "university_id", "campus_id", "province", "primary_grievance",
                                                "event_type", "engaged_before_protest", "grievance_previous_reports", "destructive",
                                                "damage_severity", "outcome_assessed_loss_amount"]].copy()
    test["university_id"] = test["university_id"].astype(str)
    if "escalation_predictions" in globals():
        test["escalation_risk"] = escalation_predictions["Logistic regression (main)"]
    if "hawkes_events" in globals() and "hot_period_share" in hawkes_events:
        test["hot_period_share"] = test["event_id"].map(hawkes_events.set_index("event_id")["hot_period_share"])
    save_frame(test, "protests_test", index=False)
    headline.update(split_date=str(SPLIT_DATE.date()), test_start=str(test["event_start_date"].min().date()),
                    test_end=str(test["event_start_date"].max().date()), destructive_base_rate=float(model_df["destructive"].mean()))
export_block("protests", block_protests)

# ---- MODEL 1A-1D: Hawkes hot periods and next-day early warning (every test day x university) ----
def block_hawkes():
    days = HAWKES_T0 + pd.to_timedelta(test_days, unit="D")
    frames = []
    for position, uni in enumerate(UNIVERSITIES):
        frames.append(pd.DataFrame({"date": days, "university_id": uni,
                                    "expected_hawkes": forecasts["Hawkes, size-aware (main model)"][:, position],
                                    "expected_seasonal": forecasts["Poisson (season + university only)"][:, position],
                                    "observed": observed_counts[:, position], "observed_destructive": observed_destructive[:, position]}))
    save_frame(pd.concat(frames, ignore_index=True), "hawkes_daily", index=False)
    save_frame(hawkes_profile, "hawkes_profile", index=False)
    save_frame(clustering_table, "hawkes_clustering")
    save_frame(sensitivity.rename_axis("university_id"), "hawkes_sensitivity")
    save_frame(hawkes_comparison, "hawkes_comparison")
    save_frame(early_warning_table, "early_warning_scores")
    headline.update(hot_period_days=float(1 / HAWKES_BETA), hot_period_half_life=float(np.log(2) / HAWKES_BETA),
                    early_warning_auc=float(early_warning_table.loc["AUC: any protest that day", "Hawkes, size-aware (main model)"]),
                    seasonal_auc=float(early_warning_table.loc["AUC: any protest that day", "Poisson (season + university only)"]))
export_block("model1_hawkes", block_hawkes)

# ---- MODEL 1G: one-week-ahead forecast per university (for the early-warning watchlist) ----
def block_week_ahead():
    days = HAWKES_T0 + pd.to_timedelta(test_days, unit="D")
    full = len(week_observed)
    frames = []
    for position, uni in enumerate(UNIVERSITIES):
        observed_week = np.full(len(test_days), np.nan)
        observed_week[:full] = week_observed[:, position]
        frames.append(pd.DataFrame({"date": days, "university_id": uni,
                                    "expected_week": week_forecast[:, position], "expected_week_seasonal": week_seasonal[:, position],
                                    "chance_week": 1 - np.exp(-week_forecast[:, position]), "observed_week": observed_week}))
    save_frame(pd.concat(frames, ignore_index=True), "hawkes_week", index=False)
    save_frame(week_ahead_table, "week_ahead_scores")
    save_frame(week_calibration, "week_calibration")
    save_frame(pd.DataFrame({"university_id": UNIVERSITIES, "destructive_share": destructive_share}), "university_destructive_share", index=False)
    if "wave_alert_table" in globals():                                   # next-wave alert (Model 2d)
        save_frame(wave_alert_table, "wave_alert_scores")
        save_frame(pd.DataFrame([{"start": days[a], "end": days[b]} for a, b in wave_episodes]), "wave_episodes", index=False)
        headline.update(wave_level=float(wave_level), wave_alert_level=float(wave_alert_level),
                        seasonal_alert_level=float(seasonal_alert_level), wave_share=float(WAVE_SHARE))
    headline.update(week_auc=float(week_ahead_table.loc["AUC: any protest in the next 7 days", "Hawkes, size-aware (main model)"]),
                    week_seasonal_auc=float(week_ahead_table.loc["AUC: any protest in the next 7 days", "Seasonal only (Poisson)"]),
                    week_calibration_gap=float((week_calibration["predicted"] - week_calibration["observed"]).abs().max()))
export_block("model1g_week_ahead", block_week_ahead)

# ---- MODEL 1E-1F: does protest spread? linkage structures, event study, time reversal, verdict ----
def block_contagion():
    save_frame(structure_table, "linkage_structures")
    curves = pd.DataFrame({f"{kind} | {where}": curve for (kind, where), curve in event_study_curves.items()}, index=offsets)
    save_frame(curves.rename_axis("day_offset"), "event_study_curves")
    save_frame(event_study_table, "event_study_table")
    save_frame(reversal_table, "time_reversal")
    headline.update(contagion_found=bool(directional), after_before_destructive_same=float(same_destructive_ratio),
                    forward_gain=float(forward_gain), backward_gain=float(reversed_gain))
export_block("model1_contagion", block_contagion)

# ---- MODEL 2A-2B: escalation scores, drivers, and the fitted driver model for live what-ifs ----
def block_escalation():
    save_frame(escalation_table, "escalation_scores")
    save_frame(driver_table, "escalation_drivers")
    save_frame(shap_importance.rename("mean_abs_shap").to_frame(), "escalation_shap")
    joblib.dump(driver_model, f"{ARTIFACTS}/escalation_driver_model.joblib")
    base = escalation_test[DRIVER_COLUMNS].copy()                       # the unseen protests the what-if sliders edit
    base["event_start_date"] = escalation_test["event_start_date"].to_numpy()
    save_frame(base, "escalation_whatif_base", index=False)
    save_json({"categorical": ESCALATION_CATEGORICAL, "numeric": DRIVER_NUMERIC, "columns": DRIVER_COLUMNS,
               "engagement_columns": ["engaged_before_protest", "prior_engagement_held"]}, "escalation_model_columns")
    headline.update(escalation_auc=float(escalation_table.loc["Logistic regression (main)", "AUC"]),
                    lightgbm_auc=float(escalation_table.loc["LightGBM", "AUC"]),
                    engagement_effect_pp=float(driver_table.iloc[0, 0]))
export_block("model2_escalation", block_escalation)

# ---- MODEL 3: why some universities lose more ----
def block_university_losses():
    save_frame(university_table.rename_axis("university_id"), "university_losses")
    save_frame(variance_share.rename("share").to_frame(), "university_variance_share")
    if "odds_table" in globals():
        save_frame(odds_table, "damage_odds")
    headline.update(frequency_share=float(variance_share.iloc[0]))
export_block("model3_universities", block_university_losses)

# ---- MODEL 4: Bayesian network tables, so the dashboard can recompute any action mix exactly as damage_under() does ----
def block_bayes_net():
    damage_cpd = protest_network.get_cpds("Damage")
    action_cpd = protest_network.get_cpds("Action before protest")
    np.save(f"{ARTIFACTS}/bn_damage_values.npy", damage_cpd.values.reshape(len(NODE_STATES["Damage"]), -1))
    np.save(f"{ARTIFACTS}/bn_action_values.npy", action_cpd.values.reshape(len(NODE_STATES["Action before protest"]), -1))
    population = bn_df[["Season", "Funding delay", "Repeat grievance", "SRC involved"]].value_counts(normalize=True).rename("share").reset_index()
    save_frame(population, "bn_population", index=False)
    save_json({"node_states": NODE_STATES, "damage_parents": list(damage_cpd.variables[1:]), "action_parents": list(action_cpd.variables[1:]),
               "cost_per_damage_level": cost_per_damage_level.to_dict(), "protests_per_year": float(protests_per_year_national),
               "combined_support": int(combined_support)}, "bn_meta")
    save_frame(scenario_table, "bn_scenarios")
    save_frame(src_table, "bn_src")
    headline.update(mediation_saving_rm=float(scenario_table.loc["Mediate every grievance before a protest", "national saving per year (R m)"]))
export_block("model4_bayes_net", block_bayes_net)

# ---- MODEL 5 / 5B: actuarial loss model parameters, so the dashboard can re-simulate with sliders ----
def block_actuarial():
    np.save(f"{ARTIFACTS}/actuarial_body_losses.npy", body_losses)
    real_large_mean = float(real_large_logs.mean())
    save_json({"recent_level": float(recent_level), "dispersion_k": float(dispersion_k), "tail_quantile": TAIL_QUANTILE,
               "tail_threshold": float(tail_threshold), "gpd_shape": float(gpd_shape), "gpd_scale": float(gpd_scale),
               "credibility_k": float(credibility_k), "credibility_z": float(credibility_z), "tail_factor": float(tail_factor),
               "real_large_log_mean": real_large_mean, "synthetic_log_mean": float(synthetic_log_mean),
               "n_real_large": int(len(real_large_logs)), "simulated_years": SIMULATED_YEARS,
               "mediation_multiplier": float(mediation_multiplier)}, "actuarial_params")
    save_frame(risk_table, "actuarial_risk")
    save_frame(real_episodes, "real_episodes", index=False)
    for name in ["backtest_table", "sensitivity_table"]:
        if name in globals():
            save_frame(globals()[name], f"actuarial_{name.replace('_table', '')}")
    main = risk_table.loc["With real-data credibility (main)"]
    headline.update(expected_loss_rm=float(main["expected (R m)"]), var995_rm=float(main["1-in-200 year VaR 99.5% (R m)"]))
export_block("model5_actuarial", block_actuarial)

# ---- MODEL 5C / 5D: risk price per university, now vs with engagement ----
def block_pricing():
    save_frame(price_table.rename_axis("university_id"), "risk_price")
    save_frame(comparison.rename_axis("university_id"), "risk_price_engagement")
export_block("model5_pricing", block_pricing)

# ---- MODEL 6: quantum benchmark tables ----
def block_quantum():
    save_frame(race_table, "quantum_race")
    if "scaling_table" in globals():
        save_frame(scaling_table, "quantum_scaling")
export_block("model6_quantum", block_quantum)

# ---- MODEL 7: plain-language summary ----
def block_summary():
    save_frame(model_summary, "model_summary")
export_block("model7_summary", block_summary)

# ---- MODEL 8: grievance signal feed ----
def block_signals():
    save_frame(grievance_signals, "grievance_signals", index=False)
    save_frame(signal_table, "grievance_signal_scores")
    save_frame(word_weights.rename("weight").to_frame().rename_axis("term"), "grievance_signal_words")
    headline.update(signal_model=SIGNAL_MODEL, signal_text_helps=bool(TEXT_HELPS), signal_window_days=WARNING_DAYS,
                    signal_auc=float(signal_table.loc[SIGNAL_MODEL, "AUC"]),
                    signal_precision=float(signal_table.loc[SIGNAL_MODEL, "flagged that were followed by a protest (precision)"]),
                    signal_words_auc=float(signal_table.loc["Words only (TF-IDF)", "AUC"]))
export_block("model8_signals", block_signals)

# ---- Figures 11-15 (what tips a protest, and the impact on learning): the numbers behind the pictures ----
def block_impact_tables():
    save_frame(ct_griev, "fig11_grievance_triggers")
    rows = []
    for column, label in [("prior_engagement_clean", "Engagement held before the protest"), ("mediation_clean", "Mediation during the protest")]:
        for status in ["Yes", "No"]:
            part = pi_enriched[pi_enriched[column] == status]
            rows.append({"action": label, "held": status, "protests": len(part),
                         "damage_rate": float((part["property_damage_occurred"] == True).mean())})
    save_frame(pd.DataFrame(rows), "fig12_engagement_damage", index=False)
    save_frame(class_summary, "fig13_assets")
    save_frame(claims_by_cat, "fig13_claims_by_asset")
    save_frame(rec_df, "fig14_recovery", index=False)
    save_frame(summary_by_damage, "academic_impact")
    save_frame(recovery_by_alt.reset_index() if hasattr(recovery_by_alt, "reset_index") else recovery_by_alt, "recovery_by_online", index=False)
    save_frame(overall_awareness.rename("percent").rename_axis("measure").reset_index().assign(
        measure=lambda d: d["measure"].str.replace("\n", " ", regex=False)), "fig15_awareness", index=False)
    save_frame(camp_grp, "fig15_campaign")
    if "university_id" in pi_enriched.columns:                  # per-university impact, for the cost calculator
        destructive = pi_enriched[pi_enriched["property_damage_occurred"] == True]
        save_frame(destructive.groupby("university_id").agg(
            destructive_protests=("event_id", "count"), teaching_days_lost=("teaching_days_lost", "mean"),
            recovery_days=("recovery_duration_days", "mean"), students_affected=("students_affected", "mean"),
            online_fallback=("alternative_learning_activated", "mean")), "university_impact")
    status_quo = scenario_table.loc["Status quo (what happened)"]
    headline.update(cost_per_destructive_protest_r=float(status_quo["insured loss per protest (2025 R)"] / status_quo["P(destructive)"]))
export_block("impact_tables", block_impact_tables)

# ---- Figures from every model, for the dashboard's "notebook figures" gallery ----
def block_figures():
    folders = {MODEL_FIGS, globals().get("FIGS", MODEL_FIGS), globals().get("OUT_DIR", MODEL_FIGS)}   # OUT_DIR: figures 11-15
    for folder in folders:
        for path in glob.glob(f"{folder}/*.png"):
            shutil.copy(path, f"{ARTIFACTS}/figures/")
export_block("figures", block_figures)

# ---- Manifest: what was exported, when, from which library versions ----
manifest = {"contract_version": CONTRACT_VERSION, "exported_at": datetime.datetime.now().isoformat(timespec="seconds"),
            "disclaimer": DISCLAIMER, "blocks": export_status, "headline": headline,
            "versions": {"python": platform.python_version(), "pandas": pd.__version__, "numpy": np.__version__, "sklearn": sklearn.__version__}}
save_json(manifest, "manifest")
for name, status in export_status.items():
    print(f"{'OK ' if status == 'ok' else '-- '} {name:22s} {'' if status == 'ok' else status}")
print(f"\nArtifacts written to {ARTIFACTS} ({len(os.listdir(ARTIFACTS))} files)")
if "google.colab" in sys.modules:
    shutil.make_archive("/content/artifacts", "zip", ARTIFACTS)
    print("Zipped to /content/artifacts.zip: download it and unzip into the dashboard repo as artifacts/")
