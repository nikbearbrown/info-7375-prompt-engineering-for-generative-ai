"""Permission policy enforced in code (CONTRACT.md section 5). STUB."""


class PolicyError(PermissionError):
    """An action outside what the policy allows."""


def safe_write(path, text: str, results_root) -> None:
    """Write text to path, refusing anything outside results_root."""
    raise NotImplementedError


def read_incident_file(path, incidents_root) -> str:
    """Read a file, refusing anything outside incidents_root."""
    raise NotImplementedError


def model_command(prompt: str) -> list:
    """The exact command used to call the model, with its tools turned off."""
    raise NotImplementedError
