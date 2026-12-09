# MODEL 8 — Grievance signals: can the words in a grievance, or the facts recorded with it, warn of a protest within 30 days?
# Paste this cell AFTER MODEL 7 (it uses data, model_df, SPLIT_DATE, SEED, rng, MODEL_FIGS and the theme colours).
# Each grievance is treated like a message: text + sender (reporting channel) + time + place (campus).
# Only facts known ON THE DAY the grievance is reported are used (no acknowledgement, intervention or resolution fields).
from sklearn.feature_extraction.text import TfidfVectorizer
from scipy.sparse import hstack, csr_matrix

WARNING_DAYS = 30                                                    # a "hit" = the linked protest starts 1-30 days after the report

# One row per grievance (the raw file repeats some grievance ids), dates parsed defensively
signals = data["student_grievances"].drop_duplicates("grievance_id").copy()
signals["date_reported"] = pd.to_datetime(signals["date_reported"], format="mixed", errors="coerce")
signals = signals.dropna(subset=["date_reported"])

# Ground truth from the protest table: which protest (if any) this grievance led to, and when it started
protest_info = model_df.set_index("event_id")[["event_start_date", "destructive", "damage_severity"]]
signals["protest_event_id"] = signals["related_event_id"].where(signals["related_event_id"].isin(protest_info.index))
signals["protest_start"] = signals["protest_event_id"].map(protest_info["event_start_date"])
signals["protest_destructive"] = signals["protest_event_id"].map(protest_info["destructive"])
signals["days_to_protest"] = (signals["protest_start"] - signals["date_reported"]).dt.days
signals["protest_within_window"] = signals["days_to_protest"].between(1, WARNING_DAYS).astype(int)

# Inputs known on the reporting day
signals["text"] = (signals["grievance_description"].astype(str).str.replace("SIMULATED:", "", case=False, regex=False).str.lower())
signals["category"] = signals["grievance_category"].astype(str).str.strip().str.capitalize()
signals["log_students_affected"] = np.log1p(pd.to_numeric(signals["students_affected"], errors="coerce").clip(lower=0))
signals["month"] = signals["date_reported"].dt.month.astype(str)
SIGNAL_CATEGORICAL = ["category", "reporting_channel", "collective_grievance", "university_id", "month"]
SIGNAL_NUMERIC = ["previous_reports_count", "log_students_affected"]
for column in SIGNAL_CATEGORICAL:
    signals[column] = signals[column].astype(str)

# Same time split as every other model: train before SPLIT_DATE, judge on the unseen period after it
signal_train = signals[signals["date_reported"] < SPLIT_DATE]
signal_test = signals[signals["date_reported"] >= SPLIT_DATE]
y_signal_train = signal_train["protest_within_window"].to_numpy()
y_signal_test = signal_test["protest_within_window"].to_numpy()
print(f"Grievances: {len(signals):,} ({len(signal_train):,} train, {len(signal_test):,} test); "
      f"followed by a protest within {WARNING_DAYS} days: {y_signal_train.mean():.1%} train, {y_signal_test.mean():.1%} test")
print(f"Unique description texts: {signals['grievance_description'].nunique():,} (the synthetic text is templated)")

# Three candidate models: words only, recorded details only, words + details
text_vectoriser = TfidfVectorizer(ngram_range=(1, 2), min_df=5, sublinear_tf=True).fit(signal_train["text"])
details_prep = ColumnTransformer([("numeric", Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), SIGNAL_NUMERIC),
                                  ("categorical", OneHotEncoder(handle_unknown="ignore"), SIGNAL_CATEGORICAL)]).fit(signal_train)
def signal_matrix(frame, use_text, use_details):
    parts = []
    if use_text:
        parts.append(text_vectoriser.transform(frame["text"]))
    if use_details:
        parts.append(csr_matrix(details_prep.transform(frame)))
    return hstack(parts).tocsr()
signal_variants = {"Words only (TF-IDF)": (True, False), "Recorded details only": (False, True), "Words + details": (True, True)}
signal_models, signal_probs = {}, {}
for label, (use_text, use_details) in signal_variants.items():
    model = LogisticRegression(C=0.3, max_iter=3000).fit(signal_matrix(signal_train, use_text, use_details), y_signal_train)
    signal_models[label] = model
    signal_probs[label] = model.predict_proba(signal_matrix(signal_test, use_text, use_details))[:, 1]

# Scores with bootstrap 95% intervals; alert threshold = top 10% of TRAINING scores (fixed before seeing the test period)
signal_boot = rng.integers(0, len(y_signal_test), size=(300, len(y_signal_test)))
signal_rows = {}
for label, (use_text, use_details) in signal_variants.items():
    prob = signal_probs[label]
    train_prob = signal_models[label].predict_proba(signal_matrix(signal_train, use_text, use_details))[:, 1]
    threshold = np.quantile(train_prob, 0.90)
    flagged = prob >= threshold
    boot_auc = [roc_auc_score(y_signal_test[idx], prob[idx]) for idx in signal_boot]
    signal_rows[label] = {"AUC": roc_auc_score(y_signal_test, prob), "AUC 95% low": np.percentile(boot_auc, 2.5),
                          "AUC 95% high": np.percentile(boot_auc, 97.5), "alert threshold": threshold,
                          "share of grievances flagged": flagged.mean(),
                          "flagged that were followed by a protest (precision)": y_signal_test[flagged].mean() if flagged.any() else np.nan,
                          "protests warned about (recall)": y_signal_test[flagged].sum() / max(y_signal_test.sum(), 1)}
signal_table = pd.DataFrame(signal_rows).T
print(f"\nUnseen period (base rate {y_signal_test.mean():.1%}):")
print(signal_table.round(3).to_string())

# Does the text add anything? Paired bootstrap of AUC(words + details) - AUC(details only)
text_gain = np.array([roc_auc_score(y_signal_test[idx], signal_probs["Words + details"][idx])
                      - roc_auc_score(y_signal_test[idx], signal_probs["Recorded details only"][idx]) for idx in signal_boot])
TEXT_HELPS = np.percentile(text_gain, 2.5) > 0
SIGNAL_MODEL = "Words + details" if TEXT_HELPS else "Recorded details only"
print(f"\nWords + details minus details only: AUC {text_gain.mean():+.3f} (95% {np.percentile(text_gain, 2.5):+.3f} to {np.percentile(text_gain, 97.5):+.3f})")
print(f"Model used for the dashboard feed: {SIGNAL_MODEL} "
      f"({'the words add signal' if TEXT_HELPS else 'the words add nothing, so they are shown for context only'})")

# Words most linked to a following protest (from the words-only model), for highlighting in the feed
word_weights = pd.Series(signal_models["Words only (TF-IDF)"].coef_[0], index=text_vectoriser.get_feature_names_out()).sort_values()
print("\nWords most linked to a protest following (words-only model):", ", ".join(word_weights.tail(8).index[::-1]))

# Feed table for the dashboard: every test-period grievance, its risk, whether it was flagged, and what actually happened
grievance_signals = signal_test[["grievance_id", "date_reported", "university_id", "campus_id", "campus_name", "category",
                                 "reporting_channel", "grievance_description", "previous_reports_count", "students_affected",
                                 "protest_event_id", "protest_start", "protest_destructive", "days_to_protest", "protest_within_window"]].copy()
grievance_signals["risk"] = signal_probs[SIGNAL_MODEL]
grievance_signals["flagged"] = grievance_signals["risk"] >= signal_table.loc[SIGNAL_MODEL, "alert threshold"]
grievance_signals["outcome"] = np.where(grievance_signals["protest_within_window"] == 1, "Protest followed",
                                        np.where(grievance_signals["protest_event_id"].notna(), "Protest, outside window", "No protest"))
grievance_signals = grievance_signals.sort_values(["date_reported", "risk"], ascending=[True, False]).reset_index(drop=True)

# Figure: (left) AUC by variant; (right) hit rate among flagged grievances vs base rate
fig, axes = plt.subplots(1, 2, figsize=(12, 4))
order = list(signal_variants)
axes[0].barh(order, signal_table.loc[order, "AUC"], color=[GREY, GREEN, SAGE],
             xerr=[signal_table.loc[order, "AUC"] - signal_table.loc[order, "AUC 95% low"], signal_table.loc[order, "AUC 95% high"] - signal_table.loc[order, "AUC"]])
axes[0].axvline(0.5, color=TEXT, linestyle=":", linewidth=0.8)
axes[0].set_xlim(0.45, max(0.7, signal_table["AUC 95% high"].max() + 0.02))
axes[0].set_xlabel("AUC on unseen grievances (0.5 = coin flip)")
axes[0].set_title("What carries the warning: the words or the facts?", fontsize=10)
precision = signal_table.loc[order, "flagged that were followed by a protest (precision)"]
axes[1].bar(order, precision, color=[GREY, GREEN, SAGE])
axes[1].axhline(y_signal_test.mean(), color=RED, linestyle="--", linewidth=1, label=f"base rate {y_signal_test.mean():.0%}")
axes[1].set_ylabel(f"Flagged grievances followed by\na protest within {WARNING_DAYS} days")
axes[1].tick_params(axis="x", labelsize=8)
axes[1].legend(frameon=False)
axes[1].set_title("Hit rate of the top-10% alerts", fontsize=10)
fig.suptitle("MODEL 8: grievance signals as an early-warning feed", fontweight="bold")
fig.text(0.01, -0.04, "Trained on grievances before the split date, judged on the unseen period. Alert threshold fixed on training scores. "
         "SYNTHETIC data (Sasria SDC 2026).", fontsize=8)
fig.tight_layout()
fig.savefig(f"{MODEL_FIGS}/model8_grievance_signals.png", bbox_inches="tight")
plt.show()
