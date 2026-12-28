import json
from concurrent.futures import ProcessPoolExecutor
import solve as S
S.MS.update(w=0.1316, s=0.1184)
S.WIDTH["ms"] = {"etched width +-10 % (WORKING)": {"w": (0.1184, 0.1448)}}
with ProcessPoolExecutor(4) as ex:
    r = S.tolerance(ex, "ms")
json.dump(r, open("trim_results.json", "w"), indent=1)
for k, v in r.items():
    print(k, v["nominal_2um"], v["rss"], v["all_worst"], [(x["zdiff_at_low"], x["zdiff_at_high"]) for x in v["single"].values()])
