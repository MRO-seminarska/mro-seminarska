import math                          # za preverjanje koncnih vrednosti (isfinite)
import scipy.stats as st             # standardna napaka in Studentova t-porazdelitev
import matplotlib.pyplot as plt      # risanje grafa

from omnetpp.scave import results, chart, utils   # dostop do rezultatov in grafa v IDE

# ---------- Nastavitve grafa ----------
props = chart.get_properties()       # nastavitve iz pogovornega okna grafa
utils.preconfigure_plot(props)       # pripravi graf s temi nastavitvami

# ---------- Branje rezultatov ----------
filter_expression = props["filter"]  # pove, katere rezultate beremo
include_fields = props["include_fields"] == "true"

try:
    df = results.get_scalars(        # prebere skalarje v tabelo (DataFrame)
        filter_expression,
        include_fields=include_fields,
        include_attrs=True,
        include_runattrs=True,       # doda med drugim configname
        include_itervars=True
    )
except results.ResultQueryError as e:    # npr. napacno napisan filter
    raise chart.ChartScriptError(
        "Error while querying results: " + str(e)
    )

if df.empty:
    raise chart.ChartScriptError(
        "The result filter returned no data."
    )

# Obdrzimo samo povprecno zakasnitev, izmerjeno na strezniku
df = df[
    (df["module"] == "EthRing.server.srv") &
    (df["name"] == "endToEndDelay:mean")
].copy()

if df.empty:
    raise chart.ChartScriptError(
        "No endToEndDelay:mean results found for the server."
    )

# configname potrebujemo, da locimo nizko, srednjo in visoko obremenitev
if "configname" not in df.columns:
    raise chart.ChartScriptError(
        "The result data has no configname column."
    )

configs = ["LowLoad", "MediumLoad", "HighLoad"]   # imena iz .ini
labels = ["Nizka", "Srednja", "Visoka"]           # oznake na grafu

means = []           # povprecje za vsako konfiguracijo
lower_errors = []    # dolzina intervala navzdol
upper_errors = []    # dolzina intervala navzgor

# ---------- Povprecje in 95-% interval zaupanja ----------
for config in configs:
    group = df[df["configname"] == config]

    # Ena vrednost na ponovitev: ponovitve so med seboj neodvisne,
    # zakasnitve paketov znotraj iste ponovitve pa ne
    run_means = group.groupby("runID")["value"].mean().dropna()
    run_means = run_means[
        run_means.map(math.isfinite)     # izloci neveljavne vrednosti
    ]

    n = len(run_means)                   # stevilo ponovitev

    if n < 2:                            # z eno vrednostjo ni raztrosa
        raise chart.ChartScriptError(
            f"{config}: found only {n} valid runs; "
            "at least 2 are needed."
        )

    mean_delay = run_means.mean()                # povprecje ponovitev
    standard_error = st.sem(run_means)           # s / sqrt(n)
    t_critical = st.t.ppf(0.975, df=n - 1)       # t-kvantil za 95 % (n=10: 2.262)
    margin = t_critical * standard_error         # polsirina intervala

    means.append(mean_delay * 1000)              # * 1000: iz sekund v ms
    lower_errors.append(margin * 1000)
    upper_errors.append(margin * 1000)

    # Izpis v Console (za tabelo v porocilu)
    print(
        f"{config}: n={n}, "
        f"mean={mean_delay * 1000:.6f} ms, "
        f"95% CI=[{(mean_delay - margin) * 1000:.6f}, "
        f"{(mean_delay + margin) * 1000:.6f}] ms"
    )

# ---------- Risanje ----------
ax = plt.gca()       # trenutna os grafa
ax.clear()           # pobrise prejsnjo vsebino

x = [0.3, 0.6, 0.9]  # polozaji tock: ciljne zasedenosti povezave

ax.errorbar(                              # tocke z intervali zaupanja
    x,
    means,
    yerr=[lower_errors, upper_errors],
    fmt="o-",                             # krogci, povezani s crto
    capsize=6,                            # precne crtice na koncih intervalov
    linewidth=1.8,
    markersize=7,
    label="Simulacija: povprečje in 95-% IZ"
)

ax.set_xticks(x)
ax.set_xticklabels(labels)                # namesto stevil pise Nizka, Srednja, Visoka
ax.set_xlabel("Obremenitev omrežja")
ax.set_ylabel("Povprečni endToEndDelay [ms]")
ax.set_title(
    "Povprečni čas potovanja paketa glede na obremenitev"
)
ax.grid(True, axis="both", alpha=0.3)     # svetla mreza
ax.legend()

utils.set_plot_title(
    "Povprečni endToEndDelay glede na obremenitev"
)
utils.postconfigure_plot(props)           # uporabi se preostale nastavitve grafa

# postconfigure lahko prepise napise, zato jih nastavimo se enkrat
ax.set_xlabel("Obremenitev omrežja")
ax.set_ylabel("Povprečni endToEndDelay [ms]")
ax.set_title(
    "Povprečni čas potovanja paketa glede na obremenitev"
)

utils.export_image_if_needed(props)       # izvoz slike, ce je vklopljen
utils.export_data_if_needed(df, props)    # izvoz podatkov, ce je vklopljen