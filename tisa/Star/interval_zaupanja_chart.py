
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

x = [0.3, 0.6, 0.9]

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
ax.set_xticklabels(labels)
ax.set_xlabel("Obremenitev omrežja")
ax.set_ylabel("Povprečni endToEndDelay [ms]")
ax.set_title(
    "Povprečni čas potovanja paketa glede na obremenitev"
)
ax.grid(True, axis="both", alpha=0.3)
ax.legend()

utils.set_plot_title(
    "Povprečni endToEndDelay glede na obremenitev"
)
utils.postconfigure_plot(props)

# Restore the desired labels after Scave configuration
ax.set_xlabel("Obremenitev omrežja")
ax.set_ylabel("Povprečni endToEndDelay [ms]")
ax.set_title(
    "Povprečni čas potovanja paketa glede na obremenitev"
)

utils.export_image_if_needed(props)
utils.export_data_if_needed(df, props)


# Z naraščanjem obremenitve omrežja se povprečni čas potovanja paketa 
# povečuje. Največja zakasnitev je bila izmerjena pri visoki obremenitvi. 
# Rezultati kažejo, da večja količina prometa vpliva na čas dostave paketov. 
# Z 95-% intervali zaupanja ocenimo tudi statistično negotovost povprečij med
# ponovitvami simulacije.
#
#.. za porocilo
### Analiza povprečnega časa potovanja paketa
# Rezultati simulacij kažejo, da se povprečni čas potovanja paketa 
# (`endToEndDelay`) povečuje z obremenitvijo omrežja. 
# Pri nizki obremenitvi je zakasnitev najmanjša, pri srednji se nekoliko 
# poveča, pri visoki obremenitvi pa je povečanje izrazitejše.
# Razlog je večja količina paketov, ki tekmujejo za prenos prek skupne 
# povezave med stikalom in strežnikom. Ko paketi prihajajo hitreje, 
# se lahko dlje zadržujejo v izhodni vrsti, preden se prenesejo. 
# Zato se poveča čas od pošiljanja do prejema paketa.

# Za oceno statistične zanesljivosti smo za vsako konfiguracijo 
# izvedli več ponovitev simulacije in izračunali 95-% interval 
# zaupanja s Studentovo t-porazdelitvijo. Ožji interval pomeni 
# natančnejšo oceno povprečja, širši pa večjo negotovost zaradi 
# razlik med ponovitvami.

# Izmerjene vrednosti zasedenosti povezave uporabimo za preverjanje, 
# ali konfiguracije dejansko predstavljajo nizko(rho=0.2812), srednjo(rho=0.6026) in visoko(rho=0.8975) 
# obremenitev.

# racun je v grafi_parametri.py

