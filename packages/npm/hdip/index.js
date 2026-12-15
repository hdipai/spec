'use strict';
// HDIP (High Density Instruction Protocol). Early alpha: converts the ASCII alias of an
// HDIP 0.1 instruction line to its Unicode form and back. Full reader coming. https://hdip.ai
const TO_UNI = [['[[', '⟦'], [']]', '⟧'], ['<=', '≤'], ['>=', '≥']];

function toUnicode(line) {
  let s = line.trim();
  for (const [a, u] of TO_UNI) s = s.split(a).join(u);
  return s.replace(/^⟦([A-Z?]{2,5})<(.*)>(\||⟧)/s, '⟦$1⟨$2⟩$3').replace(/\|!/g, '|¬');
}

function toAscii(line) {
  let s = line.trim();
  for (const [a, u] of TO_UNI) s = s.split(u).join(a);
  return s.replace(/⟨/g, '<').replace(/⟩/g, '>').replace(/\|¬/g, '|!');
}

module.exports = { toUnicode, toAscii, version: '0.1.0-alpha.1' };
