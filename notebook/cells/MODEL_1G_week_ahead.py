# MODEL 1G — One-week-ahead early warning: expected protests per university over the next 7 days (unseen test period)
#
# Same fitted Hawkes model as 1C/1D. MODEL 1D gives tomorrow; the early-warning system promised a 7-to-14-day view.
# Starting from the protests already seen at the start of each test day, the expected number of protests over the next
# 7 days is the seasonal baseline plus the influence of past protests that falls inside the week, plus the knock-on
# protests that new protests during the week would add (the hot-period part of the model, solved forward in small steps).
# Nothing here is refitted: it only uses hawkes_params, HAWKES_BETA and the 1D history.
# Paste after MODEL 1D (needs: hawkes_params, poisson_fit, LAYOUT, HAWKES_BETA, test_days, history_all,
# history_destructive, daily_baseline, observed_counts, observed_destructive, event_uni, event_destructive, train_mask).

WEEK = 7
STEPS_PER_DAY = 24

# Share of each university's training protests that turned destructive (used for the knock-on effect and for the watchlist)
destructive_share = (np.bincount(event_uni[train_mask], event_destructive[train_mask], N_UNI)
                     / np.maximum(np.bincount(event_uni[train_mask], minlength=N_UNI), 1))

def week_ahead_expected(params, free_receiver, with_excitation=True):
    """Expected protests per university over the next WEEK days, from the start of every test day."""
    layout = param_layout(len(NATIONAL), free_receiver)
    base = daily_baseline(params, free_receiver)                                   # (test days, universities)
    base = np.vstack([base, np.repeat(base[-1:], WEEK, axis=0)])                   # last days: repeat the final baseline
    days_n = len(test_days)
    if not with_excitation:
        return np.stack([base[d:d + WEEK].sum(axis=0) for d in range(days_n)])
    a_self = np.exp(params[layout["self"]])
    a_destructive = np.exp(params[layout["destructive"]])
    cross = np.exp(params[layout["cross_level"]]) * (np.exp(params[layout["receiver"]]) if free_receiver else np.ones(N_UNI))
    # kernel[j, i]: extra intensity at university j (integrated over time) from one new protest at university i
    kernel = np.tile(cross[:, None], (1, N_UNI))
    np.fill_diagonal(kernel, a_self + a_destructive * destructive_share)
    # excitation intensity at the start of each test day, from protests already seen (as in MODEL 1D)
    own = a_self * history_all + a_destructive * history_destructive
    elsewhere = cross[None, :] * (history_all.sum(axis=1, keepdims=True) - history_all)
    excitation = HAWKES_BETA * (own + elsewhere)
    total = np.zeros((days_n, N_UNI))
    dt = 1.0 / STEPS_PER_DAY
    for ahead in range(WEEK):
        mu = base[ahead:ahead + days_n]                                            # baseline on day d + ahead, for every d
        for _ in range(STEPS_PER_DAY):
            rate = mu + excitation
            total += rate * dt
            excitation = excitation + dt * (-HAWKES_BETA * excitation + HAWKES_BETA * rate @ kernel.T)
    return total

week_forecast = week_ahead_expected(hawkes_params, True)
week_seasonal = week_ahead_expected(poisson_fit.x, False, with_excitation=False)

# What actually happened in each 7-day window (only windows that end inside the test period are scored)
full = len(test_days) - WEEK + 1
week_observed = np.stack([observed_counts[d:d + WEEK].sum(axis=0) for d in range(full)])
week_observed_destructive = np.stack([observed_destructive[d:d + WEEK].sum(axis=0) for d in range(full)])

def week_scores(expected):
    expected = expected[:full]
    any_protest = (week_observed > 0).ravel()
    any_destructive = (week_observed_destructive > 0).ravel()
    in_top = expected.ravel() >= np.quantile(expected.ravel(), 0.90)
    return {"AUC: any protest in the next 7 days": roc_auc_score(any_protest, expected.ravel()),
            "AUC: destructive protest in the next 7 days": roc_auc_score(any_destructive, (expected * destructive_share).ravel()),
            "protest weeks caught in top 10% risk": any_protest[in_top].sum() / any_protest.sum(),
            "forecast ÷ observed protests (whole period)": expected.sum() / week_observed.sum()}
week_ahead_table = pd.DataFrame({"Seasonal only (Poisson)": week_scores(week_seasonal),
                                 "Hawkes, size-aware (main model)": week_scores(week_forecast)})
print(f"One-week-ahead forecasts: {full} start days x {N_UNI} universities = {full * N_UNI:,} university-weeks\n")
print(week_ahead_table.round(3).to_string())

# Is "chance of at least one protest" (1 - e^-expected) honest? Compare with how often it happened, by tenth of forecast
chance = 1 - np.exp(-week_forecast[:full].ravel())
happened = (week_observed > 0).ravel()
tenth = pd.qcut(chance, 10, labels=False, duplicates="drop")
week_calibration = (pd.DataFrame({"predicted chance": chance, "happened": happened, "tenth": tenth})
                    .groupby("tenth").agg(predicted=("predicted chance", "mean"), observed=("happened", "mean"), n=("happened", "size")))
print("\nChance of at least one protest in the next 7 days: predicted vs what happened (by tenth of the forecast)")
print(week_calibration.round(3).to_string())
print(f"Largest gap between predicted and observed: {(week_calibration['predicted'] - week_calibration['observed']).abs().max():.1%}")

# Figure: (left) calibration of the 7-day chance; (right) national 7-day totals, forecast vs observed
week_index = HAWKES_T0 + pd.to_timedelta(test_days[:full], unit="D")
fig, axes = plt.subplots(1, 2, figsize=(13, 4.3), gridspec_kw={"width_ratios": [1, 1.8]})
axes[0].plot([0, 1], [0, 1], color=GREY, linestyle=":", linewidth=1)
axes[0].plot(week_calibration["predicted"], week_calibration["observed"], marker="o", color=GREEN)
axes[0].set(xlabel="Predicted chance of a protest in the next 7 days", ylabel="Share of weeks with a protest",
            title="The 7-day chance matches what happened")
axes[1].plot(week_index, week_observed.sum(axis=1), color=GREY, linewidth=1, label="Protests in the next 7 days (observed)")
axes[1].plot(week_index, week_forecast[:full].sum(axis=1), color=RED, linewidth=1.6, label="Hawkes 7-day forecast")
axes[1].plot(week_index, week_seasonal[:full].sum(axis=1), color=GREEN, linewidth=1.2, linestyle="--", label="Seasonal-only forecast")
axes[1].set(title="Next 7 days, all universities (unseen test period)", ylabel="protests")
axes[1].legend(frameon=False, fontsize=9)
fig.suptitle("MODEL 1G: one-week-ahead early warning", fontweight="bold")
fig.text(0.01, -0.03, "Forecast made from protests already seen at the start of each day. SYNTHETIC data (Sasria SDC 2026).", fontsize=8)
fig.tight_layout()
fig.savefig(f"{MODEL_FIGS}/model1g_week_ahead.png", dpi=200, bbox_inches="tight")
plt.show()
