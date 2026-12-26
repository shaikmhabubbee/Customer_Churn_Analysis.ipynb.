import json, re

f = 'Customer_Churn_Analysis.ipynb'
nb = json.load(open(f, encoding='utf-8'))

for c in nb['cells']:
    text = ''.join(c['source'])
    text = re.sub(r'\\n(?=\r?\n|$)', '', text)
    c['source'] = text.splitlines(True)

json.dump(nb, open(f, 'w', encoding='utf-8'), indent=1)
print('Fixed')