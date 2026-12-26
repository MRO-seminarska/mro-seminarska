## ====================================================================================================================
# ANALIZA SENDINTERVAL    
## ====================================================================================================================
import os
import numpy as np
import matplotlib.pyplot as plt
from omnetpp.scave import results, chart, utils

# Preberi nastavitve grafa iz IDE
props = chart.get_properties()
utils.preconfigure_plot(props)
filter_expression = props["filter"]

# Pridobi posamezne meritve (vektorje) časov potovanja
try:
    df = results.get_vectors(
        filter_expression,
        include_attrs=True,
        include_runattrs=True,
        include_itervars=True
    )
except results.ResultQueryError as e:
    raise chart.ChartScriptError("Error while querying results: " + str(e))

if df.empty:
    raise chart.ChartScriptError("Filter ne vsebuje vektorjev endToEndDelay.")

# Želeni vrstni red in slovenski naslovi
vrstni_red = ["LowLoad", "MediumLoad", "HighLoad"]
naslovi = {
    "LowLoad": "Nizka obremenitev (1500 µs)",
    "MediumLoad": "Srednja obremenitev (700 µs)",
    "HighLoad": "Visoka obremenitev (470 µs)",
}
# Obdrži samo želene konfiguracije
df = df[df["configname"].isin(vrstni_red)]
if df.empty:
    raise chart.ChartScriptError("Filter ne vsebuje konfiguracij LowLoad, MediumLoad ali HighLoad.")

xmax = 3.0
sirina_intervala = 0.15
skupni_robovi = np.arange(0, xmax + sirina_intervala / 2, sirina_intervala)

histogrami = {}
ymax = 0
for cfg in vrstni_red:
    izbrane = df[df["configname"] == cfg]
    if izbrane.empty:
        continue
    # združi vse ponovitve in pretvori v ms
    v = np.concatenate(izbrane["vecvalue"].to_list()) * 1000.0
    counts, robovi = np.histogram(v, bins=skupni_robovi)
    delez = 100.0 * counts / len(v)
    histogrami[cfg] = (delez, robovi)
    ymax = max(ymax, delez.max())
    print(f"{cfg}: ponovitev={len(izbrane)}, paketov={len(v)}, "
          f"povprecje={v.mean():.4f} ms, max={v.max():.3f} ms, "
          f"nad {xmax} ms={100 * np.mean(v > xmax):.3f} %")

fig = plt.gcf()
fig.clf()
axes = []
for i, (cfg, (delez, robovi)) in enumerate(histogrami.items()):
    ax = fig.add_subplot(1, len(histogrami), i + 1,
                         sharex=axes[0] if axes else None,
                         sharey=axes[0] if axes else None)
    axes.append(ax)
    ax.bar(robovi[:-1], delez, width=sirina_intervala, align="edge",
           edgecolor="black", linewidth=0.5)
    ax.set_title(naslovi.get(cfg, cfg))
    ax.set_xlabel("Čas potovanja (ms)")
    ax.grid(True, alpha=0.3)

axes[0].set_xlim(0, xmax)
axes[0].set_ylim(0, ymax * 1.05)
axes[0].set_ylabel("Delež paketov (%)")
fig.set_size_inches(11, 3.6)
fig.tight_layout()

pot = os.path.abspath("sendInterval_graphs.pdf")
plt.savefig(pot, bbox_inches="tight")
print("Shranjeno v:", pot)
## ====================================================================================================================
# ANALIZA DATARATE    
## ====================================================================================================================import os
import os
import numpy as np
import matplotlib.pyplot as plt
from omnetpp.scave import results, chart, utils

# Preberi nastavitve grafa iz IDE
props = chart.get_properties()
utils.preconfigure_plot(props)
filter_expression = props["filter"]

# Pridobi vektorje časov potovanja
try:
    df = results.get_vectors(
        filter_expression,
        include_attrs=True,
        include_runattrs=True,
        include_itervars=True
    )
except results.ResultQueryError as e:
    raise chart.ChartScriptError("Error while querying results: " + str(e))

if df.empty:
    raise chart.ChartScriptError("Filter ne vsebuje vektorjev endToEndDelay.")

# Želeni vrstni red in slovenski naslovi
vrstni_red = ["Rate_10M", "Rate_100M", "Rate_1G"]
naslovi = {
    "Rate_10M": "Hitrost 10 Mb/s",
    "Rate_100M": "Hitrost 100 Mb/s",
    "Rate_1G": "Hitrost 1 Gb/s",
}

# Obdrži samo želene konfiguracije
df = df[df["configname"].isin(vrstni_red)]
if df.empty:
    raise chart.ChartScriptError(
        "Filter ne vsebuje konfiguracij Rate_10M, Rate_100M ali Rate_1G."
    )

# Fiksna X-os do 5 ms, stolpci široki 0,25 ms
xmax = 5.0
sirina_intervala = 0.25
skupni_robovi = np.arange(0, xmax + sirina_intervala / 2, sirina_intervala)

histogrami = {}
ymax = 0
for cfg in vrstni_red:
    izbrane = df[df["configname"] == cfg]
    if izbrane.empty:
        continue
    # združi vse ponovitve in pretvori v ms
    v = np.concatenate(izbrane["vecvalue"].to_list()) * 1000.0
    counts, robovi = np.histogram(v, bins=skupni_robovi)
    delez = 100.0 * counts / len(v)
    histogrami[cfg] = (delez, robovi)
    ymax = max(ymax, delez.max())
    print(f"{cfg}: ponovitev={len(izbrane)}, paketov={len(v)}, "
          f"povprecje={v.mean():.4f} ms, max={v.max():.3f} ms, "
          f"nad {xmax} ms={100 * np.mean(v > xmax):.3f} %")

# Nariši grafe
fig = plt.gcf()
fig.clf()
fig.set_size_inches(4 * len(histogrami), 4)

for i, (cfg, (delez, robovi)) in enumerate(histogrami.items()):
    ax = fig.add_subplot(1, len(histogrami), i + 1)
    ax.bar(robovi[:-1], delez, width=sirina_intervala, align="edge",
           edgecolor="black", linewidth=0.5)
    ax.set_title(naslovi.get(cfg, cfg))
    ax.set_xlabel("Čas potovanja (ms)")
    if i == 0:
        ax.set_ylabel("Delež paketov (%)")
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, ymax * 1.05)
    ax.grid(True, alpha=0.3)

fig.tight_layout()

# PDF za LaTeX
pot = os.path.abspath("datarate_graphs.pdf")
plt.savefig(pot, bbox_inches="tight")
print("Shranjeno v:", pot)
## ====================================================================================================================