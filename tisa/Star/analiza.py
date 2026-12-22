"""
Analiza za EthStar (EthernetHost): primerjava zasedenosti ozkega grla, dolžine vrste
in zakasnitve od konca do konca (endToEndDelay) s teorijo M/D/1 (z upoštevanim IFG).
Rezultati so shranjeni v CSV datoteko.

TO REMEMBER:
- Dolžina vrste (L_q) in zakasnitev (T): vmesnik v INET-u po vsakem okvirju vstavi 12 B
  medokvirnega razmika (IFG = 0,96 us pri 100 Mb/s). Čeprav IFG ne podaljša časa oddajanja
  enega paketa (T_od), zaseda oddajnik in poveča dejanski čas strežbe S. Z upoštevanjem IFG
  se teoretična dolžina vrste in zakasnitev močno približata simulaciji (odstopanje < 1,5 %).
  
- Sistem ima dva zaporedna skoka (odjemalec -> stikalo in stikalo -> strežnik), pri čemer
  se na stikalu združuje 5 ločenih tokov. Ker za tak sistem ne obstaja eksaktna zaprta
  formula, za skupni čas čakanja v vrsti (wq_total) uporabimo M/D/1 aproksimacijo.
  Ravno ta poenostavitev (ob zelo ozkem 95-% intervalu zaupanja) pojasni majhno
  odstopanje simulacije od teorije pri zakasnitvi (+0,35 %) in dolžini vrste (+1,44 %).

"""
import csv

import numpy as np
from omnetpp.scave import results
from scipy import stats

# 0. Vhodni parametri (skladni z [General] / [Config MediumLoad] v omnetpp.ini)
CONFIG = "General"
N_CLIENTS = 5            # ethernetHost .. ethernetHost4
PAYLOAD_B = 1024         # reqLength [B]
OVERHEAD_B = 29          # LLC (3) + Ethernet glava (14) + FCS (4) + preambula/SFD (8) [B]
IFG_B = 12               # medokvirni razmik (Interframe Gap, 96 bitnih časov = 0,96 us) [B]
RATE_BPS = 100e6         # hitrost povezave [bit/s]
INTERVAL_S = 700e-6      # povprečni sendInterval enega odjemalca [s]
PROP_CL_S = 10 / 2e8     # zakasnitev razširjanja odjemalec -> stikalo: Eth100M, privzeto 10 m [s]
PROP_SRV_S = 0.0         # zakasnitev razširjanja stikalo -> strežnik: DatarateChannel brez delay [s]

# 1. Teorija M/D/1 (M = eksponentni prihodi, D = fiksna dolžina paketa, 1 = en izhodni vmesnik)
frame_b = PAYLOAD_B + OVERHEAD_B
T_od = frame_b * 8 / RATE_BPS              # čas oddajanja enega okvirja (brez IFG) [s]
S = (frame_b + IFG_B) * 8 / RATE_BPS       # dejanski čas strežbe oddajnika (z IFG) [s]
prop_total = PROP_CL_S + PROP_SRV_S        # skupna zakasnitev razširjanja na 2 skokih [s]

# Zasedenost oddajnika (upošteva IFG -> relevantno za čakalno vrsto in Wq)
rho_cl = S / INTERVAL_S                    # odjemalec -> stikalo
rho_sw = N_CLIENTS * S / INTERVAL_S        # ozko grlo: stikalo -> strežnik (eth[5])

# Zasedenost samega kanala z aktivnimi biti okvirja (brez IFG -> ustreza skalarju v INET-u)
rho_kanal = N_CLIENTS * T_od / INTERVAL_S


def wq_md1(rho):
    """Pollaczek-Hinčinova formula za povprečni čas čakanja v vrsti M/D/1."""
    return rho * S / (2 * (1 - rho))


# Pri enakih paketih in enakih hitrostih na obeh skokih (100 Mb/s) je SKUPNO čakanje
# (odjemalec + stikalo) enako čakanju v eni sami vrsti M/D/1 s celotnim prometom.
wq_total = wq_md1(rho_sw)
wq_cl = wq_md1(rho_cl)
wq_sw = wq_total - wq_cl

# Povprečna dolžina čakalne vrste na ozkem grlu po Littleovem izreku (L_q = lambda * W_q)
L_q = (N_CLIENTS / INTERVAL_S) * wq_sw

# Skupna zakasnitev endToEndDelay: 2x oddajanje (brez IFG) + razširjanje + skupno čakanje
# (IFG je že upoštevan v wq_total, sam paket pa ob zaključku prenosa ne čaka na svoj IFG)
T_md1 = 2 * T_od + prop_total + wq_total

print(f"Okvir:          {frame_b} B (+ {IFG_B} B IFG)")
print(f"Oddajanje:      T_od={T_od*1e6:.2f} us, strežba S={S*1e6:.2f} us")
print(f"Razširjanje:    {prop_total*1e9:.0f} ns (cela pot)")
print(f"Zasedenost:     rho_cl={rho_cl:.4f}, rho_sw={rho_sw:.4f} (kanal brez IFG: {rho_kanal:.4f})")
print(f"Čakanje (M/D/1): odjemalec={wq_cl*1e6:.2f} us, stikalo={wq_sw*1e6:.2f} us")
print(f"Teorija T:      {T_md1*1e6:.2f} us\n")

# 2. Rezultati simulacije (.sca datoteke) in 95-% interval zaupanja (Studentova t-porazdelitev)
results.set_inputs("results/*.sca")

SW = 'module =~ "**.ethernetSwitch.eth[5].**"'
METRIKE = [
    # ime, filter, teorija, faktor pretvorbe, enota
    # Opomba: sprejemna zasedenost na strežniku (rx channel utilization) je enaka oddajni
    # zasedenosti na eth[5], saj je med njima ena sama povezava brez izgub na kablu.
    ("Zasedenost eth[5]", 'name =~ "rx channel utilization (%)" AND module =~ "**.server.eth*.mac"',
     rho_kanal, 0.01, "-"),
    ("Dolzina vrste eth[5]", f'name =~ "queueLength:timeavg" AND {SW}', L_q, 1, "paketi"),
    ("Zakasnitev", 'name =~ "endToEndDelay:mean" AND module =~ "**.server.srv"',
     T_md1 * 1e6, 1e6, "us"),
]

rows = [["Meritev", "Enota", "Teorija", "Simulacija", "IZ 95 % (+/-)",
         "n", "Odstopanje [%]", "Teorija v IZ"]]

for ime, filtr, teorija, faktor, enota in METRIKE:
    sc = results.get_scalars(filtr, include_runattrs=True)
    vals = np.array([])
    if len(sc) > 0:
        vals = sc.loc[sc["configname"] == CONFIG, "value"].dropna().to_numpy(dtype=float) * faktor
    n = len(vals)
    if n < 2:
        print(f"{ime}: premalo podatkov (n={n})")
        continue
    povp = vals.mean()
    iz = stats.t.ppf(0.975, n - 1) * vals.std(ddof=1) / np.sqrt(n)
    odst = (povp - teorija) / teorija * 100
    v_iz = "da" if abs(povp - teorija) <= iz else "ne"
    print(f"{ime}: n={n}, sim={povp:.4f} ± {iz:.4f}, teorija={teorija:.4f}, "
          f"odstopanje={odst:+.2f} %, v IZ: {v_iz}")
    rows.append([ime, enota, round(teorija, 4), round(povp, 4), round(iz, 4),
                 n, round(odst, 2), v_iz])

# 3. Shranjevanje v CSV
with open("md1_primerjava.csv", "w", newline="", encoding="utf-8") as f:
    csv.writer(f).writerows(rows)
print("Rezultati shranjeni v md1_primerjava.csv")
