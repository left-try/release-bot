"""Config-file router — resolves project names to Telegram channel ID lists."""
import yaml


class ChannelRouter:
    """Loads a YAML routing config and resolves project names to channel ID lists.

    Args:
        config_path: Path to the YAML routing config file (channels.yaml).

    Raises:
        FileNotFoundError: If the config file does not exist at the given path.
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
        for project, channels in projects.items():
            if not isinstance(channels, list):
                raise ValueError(
                    f"Routing config error: project {project!r} must map to a list of channel IDs, got {type(channels).__name__}"
                )
        self._routes: dict[str, list[str]] = projects

    def resolve(self, project: str) -> list[str]:
        """Resolve a project name to a list of Telegram channel IDs.

        Args:
            project: The project identifier as declared in the routing config.

        Returns:
            List of Telegram channel ID strings for the given project.

        Raises:
            KeyError: If the project name is not present in the routing config.
        """
        try:
            return self._routes[project]
        except KeyError:
            raise KeyError(f"Unknown project: {project!r}")
