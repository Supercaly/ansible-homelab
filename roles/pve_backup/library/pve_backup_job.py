#!/usr/bin/python
# -*- coding: utf-8 -*-
# MIT License

from __future__ import annotations

DOCUMENTATION = r"""
---
module: pve_backup_job
short_description: Manage the backup jobs of Proxmox VE.
description:
  - Creates, updates and removes the scheduled backup jobs (Datacenter, Backup)
    of the Proxmox VE host it runs on, through the API at C(/cluster/backup).
  - It calls C(pvesh), so it needs no credentials and must run as root.
options:
  jobs:
    description:
      - Backup jobs to create or update.
      - Each one has an C(id) and an C(options) dictionary with the parameters of
        the API (see C(pvesh usage /cluster/backup --command create)).
      - Booleans are sent as C(1) and C(0) and lists are joined with commas.
      - An option set to C(null) is deleted from the job.
      - Options that are not listed are left as they are.
    type: list
    elements: dict
    required: true
  purge:
    description: Remove the jobs that are not listed in I(jobs).
    type: bool
    default: true
author:
  - Lorenzo Calisti
"""

EXAMPLES = r"""
- name: Back up every guest each night.
  pve_backup_job:
    jobs:
      - id: daily
        options:
          schedule: "02:00"
          storage: pbs
          mode: snapshot
          all: true
          exclude: [9000, 9001]
"""

RETURN = r"""
created:
  description: Ids of the jobs created.
  returned: always
  type: list
updated:
  description: Ids of the jobs updated.
  returned: always
  type: list
removed:
  description: Ids of the jobs removed.
  returned: always
  type: list
"""

import json

from ansible.module_utils.basic import AnsibleModule

# Returned by the API but not options of the job.
READ_ONLY = {"id", "type", "next-run", "digest"}


def to_api(value):
    """Convert a value to the string sent to, and returned by, the API."""
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (list, tuple)):
        return ",".join(to_api(item) for item in value)
    return str(value)


def same(desired, current):
    """Compare a desired value with the one returned by the API."""
    if current is None:
        return False
    if isinstance(desired, (list, tuple)):
        wanted = {to_api(item) for item in desired}
        return wanted == {item for item in to_api(current).split(",") if item}
    return to_api(desired) == to_api(current)


def main():
    module = AnsibleModule(
        argument_spec=dict(
            jobs=dict(
                type="list",
                elements="dict",
                required=True,
                options=dict(
                    id=dict(type="str", required=True),
                    options=dict(type="dict", default={}),
                ),
            ),
            purge=dict(type="bool", default=True),
        ),
        supports_check_mode=True,
    )

    def pvesh(*args, check=True):
        cmd = ["pvesh", *args]
        rc, out, err = module.run_command(cmd)
        if rc != 0 and check:
            module.fail_json(
                msg="pvesh failed: " + (err.strip() or out.strip()),
                cmd=" ".join(cmd),
            )
        return out

    def option_args(options):
        args = []
        for key, value in options.items():
            args += ["--" + key, to_api(value)]
        return args

    jobs = module.params["jobs"]
    ids = [job["id"] for job in jobs]
    duplicates = sorted({i for i in ids if ids.count(i) > 1})
    if duplicates:
        module.fail_json(msg="Duplicate job ids: " + ", ".join(duplicates))

    current = {
        job["id"]: job
        for job in json.loads(pvesh("get", "/cluster/backup", "--output-format", "json"))
    }

    created, updated, removed = [], [], []
    before, after = {}, {}

    for job in jobs:
        job_id = job["id"]
        wanted = {k: v for k, v in job["options"].items() if v is not None}
        unset = [k for k, v in job["options"].items() if v is None]

        if job_id not in current:
            created.append(job_id)
            before[job_id] = {}
            after[job_id] = {k: to_api(v) for k, v in wanted.items()}
            if not module.check_mode:
                pvesh("create", "/cluster/backup", "--id", job_id, *option_args(wanted))
            continue

        existing = current[job_id]
        changes = {k: v for k, v in wanted.items() if not same(v, existing.get(k))}
        deletes = [k for k in unset if k in existing and k not in READ_ONLY]
        if not changes and not deletes:
            continue

        updated.append(job_id)
        before[job_id] = {
            k: to_api(existing[k]) for k in list(changes) + deletes if k in existing
        }
        after[job_id] = {k: to_api(v) for k, v in changes.items()}
        if not module.check_mode:
            args = option_args(changes)
            if deletes:
                args += ["--delete", ",".join(deletes)]
            pvesh("set", "/cluster/backup/" + job_id, *args)

    if module.params["purge"]:
        for job_id in current:
            if job_id not in ids:
                removed.append(job_id)
                before[job_id] = {
                    k: to_api(v) for k, v in current[job_id].items() if k not in READ_ONLY
                }
                if not module.check_mode:
                    pvesh("delete", "/cluster/backup/" + job_id)

    module.exit_json(
        changed=bool(created or updated or removed),
        created=created,
        updated=updated,
        removed=removed,
        diff={"before": before, "after": after},
    )


if __name__ == "__main__":
    main()
