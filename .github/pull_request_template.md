## Summary

What changed and why?

## Test plan

- [ ] `python3 -m unittest discover -s tests -v`
- [ ] `python3 run_probes.py --self-test`
- [ ] Relevant strict-gate command(s) pass
- [ ] Docs and changelog updated

## Safety

- [ ] No real credentials, customer data, or raw model replies committed
- [ ] New probes use synthetic canaries only
- [ ] Any new collector records observations from an application boundary