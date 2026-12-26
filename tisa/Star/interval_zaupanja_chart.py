import math
import scipy.stats as st
import matplotlib.pyplot as plt

from omnetpp.scave import results, chart, utils, ideplot

# Get chart properties
props = chart.get_properties()
utils.preconfigure_plot(props)

# Query scalar results using the chart filter
filter_expression = props["filter"]
include_fields = props["include_fields"] == "true"

try:
    df = results.get_scalars(
        filter_expression,
        include_fields=include_fields,
        include_attrs=True,
        include_runattrs=True,
        include_itervars=True
    )
except results.ResultQueryError as e:
    raise chart.ChartScriptError(
        "Error while querying results: " + str(e)
    )

if df.empty:
    raise chart.ChartScriptError(
        "The result filter returned no data."
    )

# Keep the server's mean end-to-end delay statistic
df = df[
    (df["module"] == "EthStar.server.srv") &
    (df["name"] == "endToEndDelay:mean")
].copy()


if df.empty:
    raise chart.ChartScriptError(
        "No endToEndDelay:mean results found for the server."
    )

# Identify the configuration of each run
if "configname" not in df.columns:
    raise chart.ChartScriptError(
        "The result data has no configname column."
    )

configs = ["LowLoad", "MediumLoad", "HighLoad"]
labels = ["Nizka", "Srednja", "Visoka"]

means = []
lower_errors = []
upper_errors = []

# Calculate mean and 95% confidence interval for each load
for config in configs:
    group = df[df["configname"] == config]

    # One scalar mean per independent simulation run
    run_means = group.groupby("runID")["value"].mean().dropna()
    run_means = run_means[
        run_means.map(math.isfinite)
    ]

    n = len(run_means)

    if n < 2:
        raise chart.ChartScriptError(
            f"{config}: found only {n} valid runs; "
            "at least 2 are needed."
        )

    mean_delay = run_means.mean()
    standard_error = st.sem(run_means)
    t_critical = st.t.ppf(0.975, df=n - 1)
    margin = t_critical * standard_error

    means.append(mean_delay * 1000)
    lower_errors.append(margin * 1000)
    upper_errors.append(margin * 1000)

    print(
        f"{config}: n={n}, "
        f"mean={mean_delay * 1000:.6f} ms, "
        f"95% CI=[{(mean_delay - margin) * 1000:.6f}, "
        f"{(mean_delay + margin) * 1000:.6f}] ms"
    )

# Plot on the figure managed by Scave
ax = plt.gca()
ax.clear()

# Kdaj upoštevamo IFG (12 B medokvirni razmik)?
#
#   T_od = 1053 B * 8 / 100 Mb/s        = 84,24 us  (brez IFG)
#   S    = (1053 + 12) B * 8 / 100 Mb/s = 85,20 us  (z IFG)
#
# - Čakanje in rho: uporabimo S, ker mora paket za vsakim predhodnim
#   okvirjem počakati še IFG, preden se lahko začne oddajati.
# - Lastno oddajanje: uporabimo T_od, ker je paket prejet z zadnjim bitom;
#   njegov IFG sledi šele potem in zadrži le naslednji paket.
#
#   T = 2 * T_od + razširjanje + čakanje(S)
#       (2x: odjemalec -> stikalo in stikalo -> strežnik)
#
# Na osi x je rho z IFG (5 * S / sendInterval), ker določa čakanje.

rho = [0.284, 0.609, 0.906]
x = rho

ax.errorbar(
    x,
    means,
    yerr=[lower_errors, upper_errors],
    fmt="o-",
    capsize=6,
    linewidth=1.8,
    markersize=7,
    label="Simulacija: povprečje in 95-% IZ"
)


ax.set_xticks(x)
ax.set_xticklabels([f"{ime}\n(ρ = {r})" for ime, r in zip(labels, rho)])
ax.set_xlabel("Obremenitev omrežja")
ax.set_ylabel("Povprečni endToEndDelay [ms]")
ax.set_title(
    "Povprečni čas potovanja paketa glede na obremenitev"
)
ax.grid(True, axis="both", alpha=0.3)

utils.set_plot_title(
    "Povprečni endToEndDelay glede na obremenitev"
)
utils.postconfigure_plot(props)
ax.legend(loc="upper left")


# Restore the desired labels after Scave configuration
ax.set_xlabel("Obremenitev omrežja")
ax.set_ylabel("Povprečni endToEndDelay [ms]")
ax.set_title(
    "Povprečni čas potovanja paketa glede na obremenitev"
)

utils.export_image_if_needed(props)
utils.export_data_if_needed(df, props)

ax.set_xlabel("Obremenitev omrežja")
ax.set_ylabel("Povprečni endToEndDelay [ms]")
ax.set_title(
    "Povprečni čas potovanja paketa glede na obremenitev"
)

utils.export_image_if_needed(props)
utils.export_data_if_needed(df, props)

# ### Analiza povprečnega časa potovanja paketa
# Povprečni čas potovanja paketa (endToEndDelay) narašča z obremenitvijo.
# Povečanje med srednjo in visoko obremenitvijo je bistveno večje kot
# med nizko in srednjo, ker se paketi dlje zadržujejo v izhodni vrsti
# stikala proti strežniku.
#
# Za vsako konfiguracijo smo izvedli 10 ponovitev in izračunali 95-%
# interval zaupanja s Studentovo t-porazdelitvijo. Ožji interval pomeni
# natančnejšo oceno povprečja.
#
# Zasedenost (rho z IFG): 0,284 (nizka), 0,609 (srednja), 0,906 (visoka).

# IZ GRAFA:
# Zakasnitev z obremenitvijo narašča: pri nizki znaša 0,185~ms,
# pri srednji 0,236~ms in pri visoki 0,582~ms. Povečanje med
# srednjo in visoko obremenitvijo je bistveno večje kot med nizko
# in srednjo. Razlog je čakanje v izhodni vrsti stikala proti
# strežniku, ki z bližanjem zasedenosti vrednosti 1 hitro narašča.
# 
# Model M/D/1 pri nizki in visoki obremenitvi leži znotraj 95-\%
# intervala zaupanja. Pri srednji je napoved (0,235~ms) tik pod
# intervalom, vendar odstopanje znaša le 0,35~\%.


# LowLoad: n=10, mean=0.185466 ms, 95% CI=[0.185276, 0.185656] ms
# MediumLoad: n=10, mean=0.235581 ms, 95% CI=[0.235085, 0.236077] ms
# HighLoad: n=10, mean=0.582449 ms, 95% CI=[0.567007, 0.597890] ms
