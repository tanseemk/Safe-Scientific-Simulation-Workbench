'use strict';

const { spawnSync } = require('node:child_process');
const { findPython } = require('./py.js');

function version(command, args) {
  const result = spawnSync(command, args, { encoding: 'utf8' });
  return result.status === 0 ? result.stdout.trim() : null;
}

const node = version(process.execPath, ['--version']);
const python = findPython();
const pyVersion = python
  ? version(python.cmd, [...python.pre, '--version'])
  : null;

console.log(`Node: ${node || 'not found'}`);
console.log(`Python: ${pyVersion || 'not found (3.12 required)'}`);
console.log(`Working tree: ${process.cwd()}`);

process.exit(node && pyVersion ? 0 : 1);
