"""Convert the supplied Phase 4 snapshot without unpickling executable objects."""
import csv,struct,json,statistics,re
from pathlib import Path
from inference import predict
root=Path(__file__).parent/'team/bhoj'
def rows(name):
    with (root/name).open() as f:
        return list(csv.DictReader(f))
raw=(root/'models/bhoj_demand_model.joblib').read_bytes()
def arrays(key,kind):
    marker=(key+'[$'+kind+'#L').encode()
    for part in raw.split(marker)[1:]:
        size=int.from_bytes(part[:8],'big')
        assert 0<size<=63
        yield struct.unpack_from('>'+str(size)+('i' if kind=='l' else 'f'),part,8)
trees=list(zip(arrays('left_children','l'),arrays('right_children','l'),arrays('split_indices','l'),arrays('split_conditions','d'),strict=True))
assert len(trees)==300
bias=float(re.findall(rb'base_scoreSL.{8}\[([0-9.E+-]+)\]',raw,re.S)[-1])
test=rows('reports/test_predictions.csv')
held={r['event_id'] for r in test}
train=[r for r in rows('data/wedding_demand.csv') if r['event_id'] not in held]
features=json.loads((root/'models/model_metadata.json').read_text())['features']
scale=[]
for k in features[:8]:
    xs=[float(r[k]) for r in train]
    scale.append((k,statistics.mean(xs),statistics.pstdev(xs)))
cats=[(k,sorted({r[k] for r in train})) for k in features[8:]]
model=dict(trees=trees,scale=scale,cats=cats,bias=bias)
errors=[abs(predict(r,model)-float(r['predicted_servings'])) for r in test]
print(len(errors),max(errors),statistics.mean(errors))
assert len(errors)==2043 and max(errors)<0.001
Path(__file__).with_name('forest.json').write_text(json.dumps(model,separators=(',',':')))
