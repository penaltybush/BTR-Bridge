# Contributing to BTR-Bridge

Thank you for your interest in contributing! Contributions of all kinds are welcome, including bug reports, new remote configurations, code improvements and documentation fixes.

## Content Guidelines

Although this project relates to controlling intimate interaction hardware. All contributions must be kept to a general-audience technical level. Explicit language is not permitted; where anatomical or product terminology is necessary, please use correct technical or manufacturer trade names.

## Reporting Bugs

Please [open an issue](https://github.com/penaltybush/BTR-Bridge/issues) and include:

- A clear description of the problem
- Steps to reproduce it
- The device and remote model you are using
- MicroPython version (`import sys; print(sys.version)`)
- Any relevant output from the serial console

## Adding a New Remote Configuration

This is the most valuable contribution you can make. If you have an F-Machine model not yet listed in the README, please capture its RF codes and submit them.

### What to provide in your pull request

- Model name
- Remote code
- RF carrier frequency (MHz)
- The 12-symbol OOK codes for each button
- A brief description of the hardware you used to capture the codes (e.g. RTL-SDR + Universal Radio Hacker)
- Update the `# User Configurations` block in `config.py` as a commented-out example, following the style of the existing Gigolo (FM-G) block

### How to capture OOK codes

1. Use a software-defined radio (SDR) such as an RTL-SDR dongle to record the original remote's signal at the appropriate frequency
2. Open the recording in [Universal Radio Hacker](https://github.com/jopohl/urh) or decode it with [rtl_433](https://github.com/merbanan/rtl_433)
3. Identify the symbol encoding - refer to the [F-Machine STPIHKAL documentation](https://buttplug.io/stpihkal/protocols/f-machine/f-machine-rf) for protocol context
4. Map the bit pattern to the `0`, `1`, `F` symbol notation used by `expand_signal` in `main.py`

## Code Contributions

1. Fork the repository and create a descriptive feature branch
2. Follow the coding style of the existing files:
   - 4-space indentation for Python files (enforced by `.editorconfig`)
   - Keep all user-configurable values in `config.py`
   - Add comments to any non-obvious logic
3. Test your changes on real hardware before opening a pull request
4. For significant changes, please open an issue first to discuss the approach
5. Include a summary of what was changed and why in the pull request description

## Hardware Notes

- Target platform is the **Raspberry Pi Pico W**.
- The **Raspberry Pi Pico W 2** has not been tested; results may vary.
- The **CC1101** module must be appropriate for your device's operating frequency - modules are typically sold as 433 MHz or 868 MHz variants.
- The CC1101 is a **3.3 V device**; do not connect it to 5 V supply or signal pins.

## Licence

By submitting a contribution you agree that your work will be released under the [MIT Licence](LICENSE) that covers this project.
