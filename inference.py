"""Portable inference for the team's numeric splits and dense one-hot inputs."""
import json,struct
from pathlib import Path
from functools import lru_cache

def f32(n):
    return struct.unpack('f',struct.pack('f',n))[0]

@lru_cache(maxsize=1)
def load():
    return json.loads(Path(__file__).with_name('forest.json').read_text())

def predict(row,model=None):
    model=model or load()
    features=[f32((float(row[k])-mean)/std) for k,mean,std in model['scale']]
    for key,choices in model['cats']:
        features.extend(int(row[key]==item) for item in choices)
    result=f32(model['bias'])
    for left,right,index,threshold in model['trees']:
        i=0
        while left[i]!=-1:
            i=left[i] if features[index[i]]<threshold[i] else right[i]
        result=f32(result+threshold[i])
    return max(0,result)
