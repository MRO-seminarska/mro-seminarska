"""Analiza konfiguracije Prekinitev (obroč z RSTP, prekinitev sw0-sw1 pri t = 10 s).

Izpiše čas obnove in število izgubljenih okvirjev (povprečje in 95-% IZ)
ter nariše graf prejetih okvirjev na strežniku v prekinitev.pdf.
"""
import os

import numpy as np
import matplotlib.pyplot as plt
from omnetpp.scave import results

T_IZPAD = 10.0    # čas prekinitve [s]
T_KONEC = 22.0    # odjemalci nehajo pošiljati [s]
SIRINA = 0.1      # širina razreda na grafu [s]

results.set_inputs(["results/Prekinitev-*.sca", "results/Prekinitev-*.vec"])

# Samo odjemalci: strežnikovi okvirji ne smejo šteti med poslane
poslani = results.get_scalars(
    'module =~ "EthRing.ethernetHost*.cli" AND name =~ "packetSent:count"')
prejeti = results.get_scalars(
    'module =~ "EthRing.server.srv" AND name =~ "packetReceived:count"')
vektorji = results.get_vectors(
    'module =~ "EthRing.server.srv" AND name =~ "packetReceived:vector*"')

if vektorji.empty:
    raise SystemExit("Ni vektorjev. Preveri mapo results in zaženi Prekinitev.")

casi, izgube, vsi = [], [], []
for _, vrstica in vektorji.iterrows():
    run = vrstica["runID"]
    t = np.sort(np.asarray(vrstica["vectime"]))
    vsi.append(t)

    # najdaljša vrzel v sprejemu okoli prekinitve
    w = np.append(t[(t > T_IZPAD - 0.1) & (t < T_KONEC)], T_KONEC)
    d = np.diff(w)
    i = np.argmax(d)
    obnova = w[i + 1] - T_IZPAD

    s = poslani.loc[poslani.runID == run, "value"].sum()
    r = prejeti.loc[prejeti.runID == run, "value"].sum()
    casi.append(obnova)
    izgube.append(s - r)
    print(f"{run}: vrzel={d[i]:.6f} s, obnova={obnova:.6f} s, "
          f"poslani={s:.0f}, prejeti={r:.0f}, izgubljeni={s - r:.0f}")


print(f"Povprečni čas obnove [s]: {np.mean(casi):.6f}")
print(f"Povprečno število izgubljenih okvirjev: {np.mean(izgube):.0f}")

vsi_casi = np.concatenate(vsi)

# Kontrolni izpis: povprečna hitrost sprejema po sekundah
print("\nPrejeti okvirji na sekundo (povprečje ponovitev):")
sekunde = np.arange(8, int(T_KONEC) + 1)
n_s, _ = np.histogram(vsi_casi, bins=sekunde)
for zacetek, n in zip(sekunde[:-1], n_s):
    print(f"  {zacetek:2d}-{zacetek + 1:2d} s: {n / len(vsi):7.0f}")

# Graf
robovi = np.arange(8.0, T_KONEC + SIRINA / 2, SIRINA)
n, _ = np.histogram(vsi_casi, bins=robovi)

plt.figure(figsize=(10, 3.6))
plt.step(robovi[:-1], n / len(vsi) / SIRINA, where="post")
plt.axvline(T_IZPAD, color="red", linestyle="--", label="prekinitev")
plt.xlabel("Čas simulacije (s)")
plt.ylabel("Prejeti okvirji na sekundo")
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()

pot = os.path.abspath("prekinitev.pdf")
plt.savefig(pot, bbox_inches="tight")
print("\nShranjeno v:", pot)