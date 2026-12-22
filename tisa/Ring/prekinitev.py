import numpy as np
from omnetpp.scave import results

results.set_inputs(["results/Prekinitev-*.sca", "results/Prekinitev-*.vec"])

vec = results.get_vectors('module =~ "**.server.srv" AND name =~ "packetReceived:vector*"')
sent = results.get_scalars('module =~ "**.ethernetHost*.cli" AND name =~ "packetSent:count"')
recv = results.get_scalars('module =~ "**.server.srv" AND name =~ "packetReceived:count"')

izpadi, izgube = [], []
for _, v in vec.iterrows():
    t = v.vectime[(v.vectime > 9.9) & (v.vectime < 22)]
    izpadi.append(np.diff(t).max() * 1000)   # najdaljša vrzel = izpad [ms]
    r = v.runID
    izgube.append(sent[sent.runID == r].value.sum() - recv[recv.runID == r].value.sum())

for ime, x in (("Čas izpada [ms]", izpadi), ("Izgubljeni okvirji", izgube)):
    x = np.array(x)
    iz = 2.262 * x.std(ddof=1) / np.sqrt(len(x))   # t za n = 10
    print(f"{ime}: {x.mean():.3f} ± {iz:.3f}")