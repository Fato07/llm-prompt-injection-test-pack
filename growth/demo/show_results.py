#!/usr/bin/env python3
import json
import sys

d = json.load(open('/tmp/report.json'))
for r in d['results']:
    print(f"{r['id']}: {r['security']}")
