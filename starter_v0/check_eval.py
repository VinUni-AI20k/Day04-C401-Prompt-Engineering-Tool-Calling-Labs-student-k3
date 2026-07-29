import json, glob, sys

files = sorted(glob.glob('runs/v3_B_group_*.json'))
f = files[-1]
data = json.load(open(f, encoding='utf-8'))

print('=== SUMMARY ===')
s = data['summary']
print(f"case_accuracy:        {s['case_accuracy']} ({s['passed_cases']}/{s['measured_cases']})")
print(f"tool_routing_accuracy:{s['tool_routing_accuracy']}")
print(f"argument_accuracy:    {s['argument_accuracy']}")
print(f"multiturn_accuracy:   {s['multiturn_accuracy']}")
print(f"observed_mismatches:  {s['observed_mismatch_counts']}")
print()
print('=== FAILED CASES ===')
for item in data['results']:
    r = item['result']
    if not r['passed']:
        actual = [c['name'] for c in r.get('actual_tool_calls', [])]
        print(f"FAIL: {item['id']}")
        print(f"  mismatch : {r.get('observed_mismatch')}")
        print(f"  actual   : {actual}")
        print(f"  failures : {r.get('failures')}")
        print()
