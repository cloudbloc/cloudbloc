"""Named targets for the existing single-workspace deployment workflows."""

import json
import re
import shutil
from dataclasses import dataclass

import configuration
import local
import project
import promotion

TOOLS = {
    "compose": ("docker",),
    "cloud-run": ("terraform",),
    "k3s": ("k3s", "docker", "terraform"),
}


@dataclass(frozen=True)
class Profile:
    name: str
    runtime: str
    port: int = 8080
    cloud: dict | None = None

    @property
    def product(self) -> str:
        return "agentbloc" if self.runtime == "k3s" else "appbloc"

    @classmethod
    def parse(cls, name: str, spec: dict) -> "Profile":
        if not re.fullmatch(r"[a-z][a-z0-9-]{0,31}", name):
            raise ValueError("Use a lowercase environment name of 1–32 characters.")
        if not isinstance(spec, dict):
            raise ValueError("Expected an environment object.")
        runtime = spec.get("runtime")
        if runtime == "compose" and set(spec) <= {"runtime", "port"}:
            port = spec.get("port", 8080)
            local.validate_port(port)
            return cls(name, runtime, port)
        if runtime == "k3s" and set(spec) == {"runtime"}:
            return cls(name, runtime)
        cloud_fields = {"runtime", "project_id", "region", "manage_project_services"}
        if runtime == "cloud-run" and set(spec) - {"service_account"} == cloud_fields:
            cloud = project.cloud_settings(spec["project_id"], spec["region"], spec["manage_project_services"])
            if "service_account" in spec:
                email = spec["service_account"]
                domain = f"@{cloud['project_id']}.iam.gserviceaccount.com"
                if not isinstance(email, str) or not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]" + re.escape(domain), email):
                    raise ValueError("Use a user-managed service account email from the target project.")
                cloud["runtime_service_account"] = {"email": email}
            return cls(name, runtime, cloud=cloud)
        raise ValueError(f"Invalid or unsupported environment settings for {name}.")


def parse(config: dict) -> dict[str, Profile]:
    specs = config.get("environments", {})
    if not isinstance(specs, dict) or ("environments" in config and not specs):
        raise ValueError("Expected a nonempty environments object.")
    profiles = {name: Profile.parse(name, spec) for name, spec in specs.items()}
    destinations = set()
    for profile in profiles.values():
        project_id = profile.cloud["project_id"] if profile.cloud else None
        destination = (profile.runtime, project_id)
        if destination in destinations:
            raise ValueError("Use distinct GCP projects and only one Compose app and K3s gateway.")
        destinations.add(destination)
    return profiles


def register(commands) -> None:
    env = commands.add_parser("env", help="Configure deployment targets")
    actions = env.add_subparsers(dest="operation", required=True)
    actions.add_parser("list")
    add = actions.add_parser("add")
    add.add_argument("name")
    target = add.add_mutually_exclusive_group(required=True)
    target.add_argument("--local", action="store_true")
    target.add_argument("--project")
    target.add_argument("--k3s", action="store_true")
    add.add_argument("--region")
    add.add_argument("--service-account", help="Existing Cloud Run runtime service account email")
    add.add_argument("--enable-apis", action="store_true")
    add.add_argument("--local-port", type=int)


def manage(args) -> None:
    config, _ = project.settings()
    profiles = parse(config)
    if args.operation == "list":
        for profile in profiles.values():
            print(profile.name, profile.product, profile.runtime)
        return
    if args.name in profiles:
        raise ValueError("Environment already exists.")
    if args.service_account is not None and args.project is None:
        raise ValueError("--service-account requires --project.")
    if args.project is None and (args.region is not None or args.enable_apis):
        raise ValueError("Region and API ownership require --project.")
    if not args.local and args.local_port is not None:
        raise ValueError("Use --local-port with --local.")
    if args.local:
        spec = {"runtime": "compose", "port": 8080 if args.local_port is None else args.local_port}
    elif args.k3s:
        spec = {"runtime": "k3s"}
    else:
        cloud = project.cloud_settings(args.project, "us-central1" if args.region is None else args.region, args.enable_apis)
        spec = {"runtime": "cloud-run", **cloud}
        if args.service_account is not None:
            spec["service_account"] = args.service_account
    config.setdefault("environments", {})[args.name] = spec
    profile = parse(config)[args.name]
    if profile.product not in config:
        raise ValueError(f"Register {profile.product} first.")
    if project.CONFIG.is_symlink():
        raise ValueError("Refusing a linked project file.")
    with local.staged_json(project.CONFIG, config) as pending:
        pending.replace(project.CONFIG)
    print(f"Review with cloudbloc plan --env {args.name} --offline")


def select(args, config: dict) -> Profile | None:
    profiles = parse(config)
    if args.env is None:
        if profiles:
            raise ValueError("Choose --env explicitly. Run cloudbloc env list.")
        return None
    if args.env not in profiles:
        raise ValueError("Unknown environment. Run cloudbloc env list.")
    profile = profiles[args.env]
    if profile.product not in config or getattr(args, "product", None) not in (None, profile.product):
        raise ValueError(f"This environment requires {profile.product}.")
    if args.action in {"render", "publish", "down"} and profile.product != "appbloc":
        raise ValueError("This operation requires an Appbloc environment.")
    if any(getattr(args, key, None) is not None for key in ("project", "region", "local_port")) or getattr(args, "enable_apis", False):
        raise ValueError("Use --env without target overrides.")
    return profile


def check(profile: Profile, config: dict, machine: bool) -> None:
    """Check executable presence without contacting any daemon or provider."""
    tools = list(TOOLS[profile.runtime])
    if profile.product == "appbloc":
        app = configuration.resolve(config["appbloc"]).app
        if profile.cloud:
            options = promotion.Options.parse(config.get("promotion", {}))
            if isinstance(app, project.SourceApp):
                if not options.repository:
                    raise ValueError("Set promotion.repository before publishing source.")
                tools.append("docker")
    missing = [tool for tool in tools if not shutil.which(tool)]
    report = dict(environment=profile.name, product=profile.product, runtime=profile.runtime,
                  required=tools, missing=missing, verified_live=False)
    if machine:
        print(json.dumps(report, sort_keys=True))
    else:
        print(f"{profile.name} ({profile.runtime}) requires {', '.join(tools)}. Offline PATH check only.")
        print("Missing: " + (", ".join(missing) or "none"))
    if missing:
        raise SystemExit(1)
