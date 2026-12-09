// Python only: the driver CLI entry point for Linux on loongarch64.
//
// compute_driver_executable() selects this file instead of package/cli.js on
// loongarch64. Callers that run the driver directly, without going through
// `python -m playwright`, reach this file too. Install commands must stop here:
// upstream has no browser builds and no dependency installer for this CPU.
//
// Set PLAYWRIGHT_LOONGARCH_ALLOW_INSTALL=1 to pass an install command to the
// upstream CLI.

const fs = require('fs');
const path = require('path');

const args = process.argv.slice(2);
const command = args[0];
const skipInstall =
  (command === 'install' || command === 'install-deps') &&
  !args.includes('--help') &&
  !args.includes('-h') &&
  process.env.PLAYWRIGHT_LOONGARCH_ALLOW_INSTALL !== '1';

if (skipInstall) {
  fs.writeSync(
    2,
    'loongarch64: browser and dependency downloads are skipped by default. ' +
      'Use the browsers on PATH, or set PLAYWRIGHT_LOONGARCH_ALLOW_INSTALL=1 ' +
      'to run this command anyway.\n',
  );
  process.exit(0);
}

require(path.join(__dirname, '..', 'driver', 'package', 'cli.js'));
