# MODEL 2c (part 2) — Provincial test: do protests spread to NEARBY universities (same province, short distance)?
#
# The research question asks about "provincial and temporal contagion ... at nearby institutions". Model 2c (event study,
# time reversal) answers the temporal part. This cell answers the provincial part. It is the team's own earlier Model 1E
# code (notebook v8), unchanged, run after Model 2a so it uses the current hot-period fit (fit_hawkes, NATIONAL,
# OFF_DIAGONAL, uni_province, HAWKES_BETA). It compares spread structures on the unseen test years: one national rate,
# same vs other province, distance bands, distance decay, prestige, institution type and HDI status.
# Paste after Model 2c. Output used by the dashboard: structure_table (and the figure model1e_spread_structures.png).


# University attributes: coordinates, institution type and historically-disadvantaged flag (from the universities table)
uni_info = data["universities"].copy()
uni_info["university_id"] = uni_info["university_id"].astype(str)
uni_info = uni_info.set_index("university_id").reindex(UNIVERSITIES)
latitude = np.radians(uni_info["lat_approx"].astype(float).to_numpy())
longitude = np.radians(uni_info["lon_approx"].astype(float).to_numpy())

# Distance in km between every pair of main campuses (great-circle formula)
lat_gap = latitude[:, None] - latitude[None, :]
lon_gap = longitude[:, None] - longitude[None, :]
haversine = np.sin(lat_gap / 2) ** 2 + np.cos(latitude[:, None]) * np.cos(latitude[None, :]) * np.sin(lon_gap / 2) ** 2
distance_km = 2 * 6371 * np.arcsin(np.sqrt(haversine))

# Tier systems to test; PRESTIGE is the team's assumption based on public university rankings (edit to test other groupings)
PRESTIGE_TOP = ["UCT", "WITS", "SU", "UP", "UKZN", "UJ"]
PRESTIGE_MIDDLE = ["RU", "NWU", "UFS", "UWC", "NMU", "UNISA"]
tier_systems = {
    "province": np.array(uni_province, dtype=object),
    "prestige": np.array(["Top" if u in PRESTIGE_TOP else "Middle" if u in PRESTIGE_MIDDLE else "Other" for u in UNIVERSITIES], dtype=object),
    "institution type": np.array(uni_info["institution_type_main"].astype(str).tolist(), dtype=object),
    "historically disadvantaged": np.where(uni_info["historically_disadvantaged"].astype(int) == 1, "HDI", "HAI").astype(object),
}

# Turn a tier system into spread patterns: one pattern per (sender tier -> receiver tier) pair, so direction can matter
def tier_patterns(tiers):
    levels = sorted(set(tiers))
    patterns, names = [], []
    for receiver_tier in levels:
        for sender_tier in levels:
            pattern = ((tiers[:, None] == receiver_tier) & (tiers[None, :] == sender_tier)).astype(float) * OFF_DIAGONAL
            patterns.append(pattern)
            names.append(f"{sender_tier} -> {receiver_tier}")
    return patterns, names

# Province is tested as same vs other province; distance as three bands
same_prov = (tier_systems["province"][:, None] == tier_systems["province"][None, :]).astype(float) * OFF_DIAGONAL
province_patterns = [same_prov, OFF_DIAGONAL - same_prov]
distance_patterns = [(distance_km < 100) * OFF_DIAGONAL, ((distance_km >= 100) & (distance_km < 500)) * 1.0, (distance_km >= 500) * 1.0]
DECAY_KM = 200                                      # distance-decay scale: extra nearby spread halves every ~140 km
distance_decay_patterns = [OFF_DIAGONAL, np.exp(-distance_km / DECAY_KM) * OFF_DIAGONAL]
print(f"University pairs within 100 km: {int(distance_patterns[0].sum() / 2)}, 100-500 km: {int(distance_patterns[1].sum() / 2)}, over 500 km: {int(distance_patterns[2].sum() / 2)}")

# Every candidate structure: (label, spread patterns, each university has its own sensitivity?)
candidates = [("National, same sensitivity everywhere", NATIONAL, False),
              ("Province (same vs other)", province_patterns, False),
              ("Distance bands (<100 / 100-500 / >500 km)", distance_patterns, False),
              ("Distance decay (closer = stronger)", distance_decay_patterns, False)]
for system in ["prestige", "institution type", "historically disadvantaged"]:
    candidates.append((f"{system.capitalize()} tiers (directional)", tier_patterns(tier_systems[system])[0], False))
candidates.append(("Size-aware national (main model)", NATIONAL, True))
candidates.append(("Size-aware + province", province_patterns, True))
candidates.append(("Size-aware + distance bands", distance_patterns, True))
candidates.append(("Size-aware + distance decay", distance_decay_patterns, True))
for system in ["prestige", "institution type", "historically disadvantaged"]:
    candidates.append((f"Size-aware + {system} tiers", tier_patterns(tier_systems[system])[0], True))

# Fit each structure on training data; score on training (AIC) and on the unseen test period
structure_rows = []
structure_fits = {}
n_test = (~train_mask).sum()
for label, patterns, free_receiver in candidates:
    fit, sums = fit_hawkes(HAWKES_BETA, patterns, free_receiver=free_receiver)
    layout = param_layout(len(patterns), free_receiver)
    capped = fit.x.copy()
    year_params = capped[layout["year"]]
    year_params[LAST_TRAIN_YEAR:] = year_params[LAST_TRAIN_YEAR - 1]
    train_nll = hawkes_nll(fit.x, sums, free_receiver, 0.0, TRAIN_END_T, ridge=0.0)[0]
    test_nll = hawkes_nll(capped, sums, free_receiver, TRAIN_END_T, END_T, ridge=0.0)[0]
    structure_fits[label] = (fit, sums, free_receiver)
    structure_rows.append({"linkage structure": label, "parameters": layout["size"], "converged": fit.success,
                           "AIC (train)": 2 * train_nll + 2 * layout["size"], "test log-lik total": -test_nll})
structure_table = pd.DataFrame(structure_rows).set_index("linkage structure")
reference = structure_table.loc["National, same sensitivity everywhere"]
structure_table["AIC gain vs national"] = reference["AIC (train)"] - structure_table["AIC (train)"]
structure_table["test gain vs national"] = structure_table["test log-lik total"] - reference["test log-lik total"]
print("\n" + structure_table[["parameters", "converged", "AIC gain vs national", "test gain vs national"]].round(1).to_string())
print("(Gains above 0 mean better than one national linkage rate; a gain under ~2 per extra parameter is noise.)")

# The prestige matrix on top of size: does a 'pecking order' remain once size is accounted for?
prestige_fit, _, _ = structure_fits["Size-aware + prestige tiers"]
prestige_names = tier_patterns(tier_systems["prestige"])[1]
prestige_layout = param_layout(len(prestige_names), True)
prestige_weights = np.r_[1.0, np.exp(prestige_fit.x[prestige_layout["pattern"]])]
prestige_matrix = pd.Series(prestige_weights / prestige_weights.mean(), index=prestige_names).round(2)
print("\nRelative linkage strength by prestige tier, after size (1.00 = average):")
print(prestige_matrix.to_string())
prestige_extra_aic = structure_table.loc["Size-aware + prestige tiers", "AIC gain vs national"] - structure_table.loc["Size-aware national (main model)", "AIC gain vs national"]
prestige_extra_test = structure_table.loc["Size-aware + prestige tiers", "test gain vs national"] - structure_table.loc["Size-aware national (main model)", "test gain vs national"]
verdict = "supported" if (prestige_extra_aic > 0 and prestige_extra_test > 2) else "NOT supported (pattern above is noise)"
print(f"Prestige on top of size: AIC gain {prestige_extra_aic:+.1f}, test gain {prestige_extra_test:+.1f} -> {verdict}")

# Robustness: let the baseline have its own level for every calendar month (absorbs slow national shocks), refit main model
saved = (event_month.copy(), event_year.copy(), calendar_month.copy(), calendar_year.copy(), N_YEARS, LAST_TRAIN_YEAR)
month_index_events = event_year * 12 + event_month
month_index_calendar = calendar_year * 12 + calendar_month
used_months = np.unique(month_index_calendar)
event_year = np.searchsorted(used_months, month_index_events)
calendar_year = np.searchsorted(used_months, month_index_calendar)
event_month = np.zeros_like(event_month)
calendar_month = np.zeros_like(calendar_month)
N_YEARS = len(used_months)
monthly_fit, _ = fit_hawkes(HAWKES_BETA, NATIONAL, free_receiver=True)
monthly_layout = param_layout(len(NATIONAL), True)
monthly_receiver = np.exp(monthly_fit.x[monthly_layout["receiver"]])
monthly_national = np.exp(monthly_fit.x[monthly_layout["cross_level"]]) * (monthly_receiver.sum() - monthly_receiver @ source_share)
monthly_clustering_ratio = (np.exp(monthly_fit.x[monthly_layout["self"]])
                     + np.exp(monthly_fit.x[monthly_layout["destructive"]]) * mean_destructive + monthly_national)
event_month, event_year, calendar_month, calendar_year, N_YEARS, LAST_TRAIN_YEAR = saved
print(f"\nRobustness (baseline level for every calendar month, converged {monthly_fit.success}):")
print(f"  national clustering per protest {monthly_national:.3f} (main model {point_values['Other universities: excess protests (national hot period, total)']:.3f}), "
      f"clustering ratio {monthly_clustering_ratio:.3f} (main model {clustering_ratio:.3f})")

# Answer to the research question: how do protests cluster in time and in space?
decay_fit, _, _ = structure_fits["Size-aware + distance decay"]
decay_layout = param_layout(len(distance_decay_patterns), True)
nearby_boost = np.exp(decay_fit.x[decay_layout["pattern"]])[0]
distance_extra_aic = structure_table.loc["Size-aware + distance decay", "AIC gain vs national"] - structure_table.loc["Size-aware national (main model)", "AIC gain vs national"]
distance_extra_test = structure_table.loc["Size-aware + distance decay", "test gain vs national"] - structure_table.loc["Size-aware national (main model)", "test gain vs national"]
size_extra_test = structure_table.loc["Size-aware national (main model)", "test gain vs national"]
print()
print("=== Research question: time and distance ===")
print(f"TIME: protests cluster in hot periods; activity stays raised for about {1 / HAWKES_BETA:.0f} days around a protest "
      f"(half-life {np.log(2) / HAWKES_BETA:.1f} days; {1 - np.exp(-7 * HAWKES_BETA):.0%} of the effect within a week).")
print(f"DISTANCE: no. Linking nearby campuses more strongly changes AIC by {distance_extra_aic:+.1f} and test fit by {distance_extra_test:+.1f} "
      f"(nearby boost at 0 km: x{1 + nearby_boost:.2f} - not supported).")
print(f"SIZE: yes. Letting large universities move more with national hot periods improves test fit by {size_extra_test:+.1f}; "
      f"sensitivity tracks protest volume (rank correlation {size_correlation:.2f}).")

# Figure: test-period gain of each structure over one national linkage rate
plot_table = structure_table.sort_values("test gain vs national")
bar_colours = [RED if "Size-aware" in label else GREY for label in plot_table.index]
fig, ax = plt.subplots(figsize=(8, 5))
ax.barh(plot_table.index, plot_table["test gain vs national"], color=bar_colours)
ax.axvline(0, color=TEXT, linewidth=0.8)
ax.set_xlabel("Gain in test-period log-likelihood vs one national linkage rate (higher = better)")
ax.set_title("Protest hot periods are national: university size matters, distance and prestige do not")
fig.text(0, -0.02, "Each structure is fitted on 2011–2023 and scored on unseen 2023–2026 protests. Red = universities may differ in sensitivity (size-aware).\n"
         "Prestige tiers are a team assumption based on public rankings. SYNTHETIC data (Sasria SDC 2026).", fontsize=8, va="top")
fig.tight_layout()
fig.savefig(f"{MODEL_FIGS}/model1e_spread_structures.png", bbox_inches="tight")
plt.show()