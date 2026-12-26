
## gledamo spreminjanje dolzine cakalne vrste od ethSwitcha do serverja

import math
from omnetpp.scave import results, chart, utils

# get chart properties
props = chart.get_properties()
utils.preconfigure_plot(props)

# collect parameters for query
filter_expression = props["filter"]
start_time = float(props["vector_start_time"] or -math.inf)
end_time = float(props["vector_end_time"] or math.inf)
omit_empty_vectors = props["omit_empty_vectors"] == "true"

# query vector data into a data frame
try:
    df = results.get_vectors(filter_expression, include_attrs=True, include_runattrs=True, include_itervars=True, start_time=start_time, end_time=end_time, omit_empty_vectors=omit_empty_vectors)
except results.ResultQueryError as e:
    raise chart.ChartScriptError("Error while querying results: " + str(e))

if df.empty:
    raise chart.ChartScriptError("The result filter returned no data.")

import numpy as np
from omnetpp.scave import vectorops
import matplotlib.pyplot as plt

@vectorops.vector_operation("Resample (sample-hold)", "resample(step=0.001, t_end=5)")
def resample(r, step=0.001, t_end=5):
    grid = np.arange(0, t_end + step, step)
    idx = np.searchsorted(r["vectime"], grid, side="right") - 1
    r["vectime"] = grid
    r["vecvalue"] = np.where(idx >= 0, r["vecvalue"][np.clip(idx, 0, None)], 0.0)
    return r

# apply vector operations
df = utils.perform_vector_ops(df, props["vector_operations"])

# plot
utils.add_legend_labels(df, props)
utils.sort_rows_by_legend(df, props)
utils.plot_vectors(df, props, sort=False)




# Stacionarna povprečna dolžina vrste na stikalu (proti strežniku)
#
# 1) Čas strežbe enega okvirja (konstanten -> "D" v M/D/1):
#    S = (1024 B podatkov + 29 B režije + 12 B IFG) * 8 / 100 Mb/s = 85,2 us
#
# 2) Zasedenost  rho = lambda * S
#    odjemalec:  rho_cl = S / T     = 0,181
#    stikalo:    rho_sw = 5 * S / T = 0,906     (T = 470 us)
#
# 3) Čas čakanja v vrsti M/D/1 :
#    Wq(rho) = rho * S / (2 * (1 - rho))
#
# 4) Pri enakih okvirjih in hitrostih je skupno povprečno čakanje na obeh
#    skokih enako čakanju v eni M/D/1 vrsti z vsem prometom, Wq(rho_sw).
#    Zato je čakanje samo na stikalu:
#    Wq_sw = Wq(rho_sw) - Wq(rho_cl) = 412,5 - 9,4 = 403,1 us
#
# (1. skok: client -> switch ..Če aplikacija ustvari nov paket, medtem ko se prejšnji še oddaja, mora novi počakati v vrsti na odjemalcu.)
# (2. skok: switch -> streznik)
#
# 5) Littlov izrek: Nq = lambda_sw * Wq_sw    (na stikalo v isto vrsto posilja 5 clientov)
#    lambda_sw = 5 / T = 10638 paketov/s  ->  Nq = 4,29 paketa
import matplotlib.pyplot as plt
plt.axhline(4.29, color="#eb6834", ls="--", label="stacionarna vrednost Nq")

utils.postconfigure_plot(props)

utils.export_image_if_needed(props)
utils.export_data_if_needed(df, props)



# agreggate smo applyal direkt na graf preko desnega klika -> apply -> agreggation

