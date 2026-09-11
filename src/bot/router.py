from dataclasses import dataclass
import yaml


@dataclass
class LLMConfig:
    """Configuration for LLM release notes generation for a project."""

    enabled: bool = True
    system: str | None = None
    prompt: str | None = None
    model: str | None = None


@dataclass
class ProjectRoute:
    """Resolved routing details for a project."""

    channels: list[str]
    template: str | None = None
    llm: LLMConfig | None = None


class ChannelRouter:
    """Loads a YAML routing config and resolves project names to channel ID lists.

    Supports project entry formats in channels.yaml:

    Form A (list) — channels only, no template override:

        projects:
          myapp:
            - "-1001234567890"

    Form B (dict) — channels plus optional template and llm overrides:

        projects:
          myapp:
            channels:
              - "-1001234567890"
            template: "{project} v{version} released!"
            llm:
              enabled: true
              system: "You write concise mobile app release notes."
              prompt: "Write 2-5 bullet points for users."

    Args:
        config_path: Path to the YAML routing config file (channels.yaml).

    Raises:
        FileNotFoundError: If the config file does not exist at the given path.
        ValueError: If a project entry is neither a list nor a dict.
    """

    def __init__(self, config_path: str) -> None:
        try:
            with open(config_path, "r", encoding="utf-8") as fh:
                data = yaml.safe_load(fh)
        except FileNotFoundError:
            raise FileNotFoundError(f"Routing config not found: {config_path}")
        if not isinstance(data, dict):
            raise ValueError(f"Routing config is empty or not a YAML mapping: {config_path}")
        projects = data.get("projects", {})
        self._routes: dict[str, ProjectRoute] = {}
        for project_name, value in projects.items():
            if isinstance(value, list):
                channels = value
                template = None
                llm_config = None
            elif isinstance(value, dict):
                channels = value.get("channels", [])
                template = value.get("template", None)
                llm_raw = value.get("llm", None)
                llm_config = None
                if isinstance(llm_raw, dict):
                    llm_config = LLMConfig(
                        enabled=llm_raw.get("enabled", True),
                        system=llm_raw.get("system"),
                        prompt=llm_raw.get("prompt"),
                        model=llm_raw.get("model"),
                    )
                elif llm_raw is not None:
                    raise ValueError(
                        f"Routing config error: project {project_name!r} 'llm' must be a mapping if present"
                    )
            else:
                raise ValueError(
                    f"Routing config error: project {project_name!r} entry must be a list of "
                    f"channel IDs or a dict with 'channels' and optional 'template' / 'llm'"
                )
            if not isinstance(channels, list):
                raise ValueError(
                    f"Routing config error: project {project_name!r} 'channels' must be a list "
                    f"of channel IDs, got {type(channels).__name__}"
                )
            self._routes[project_name] = ProjectRoute(
                channels=channels,
                template=template,
                llm=llm_config,
            )

    def resolve(self, project: str) -> tuple[list[str], str | None]:
        """Resolve a project name to a list of Telegram channel IDs and optional template.

        Args:
            project: The project identifier as declared in the routing config.

        Returns:
            Tuple of (channel_ids, template) where channel_ids is a list of Telegram
            channel ID strings and template is a custom message template string or None
            if no template override is configured for this project.

        Raises:
            KeyError: If the project name is not present in the routing config.
        """
        route = self.get_route(project)
        return (route.channels, route.template)

    def get_route(self, project: str) -> ProjectRoute:
        """Get the full ProjectRoute for a project name.

        Args:
            project: The project identifier as declared in the routing config.

        Returns:
            ProjectRoute with channels, template, and optional llm config.

        Raises:
            KeyError: If the project name is not present in the routing config.
        """
        try:
            return self._routes[project]
        except KeyError:
            raise KeyError(f"Unknown project: {project!r}")
