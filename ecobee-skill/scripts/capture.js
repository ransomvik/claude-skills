// Ecobee token capture + optional API call.
// Paste-safe: all strings are ASCII with no spaces-inside (a mid-paste newline
// can't create an "unescaped line break" SyntaxError), and no host filter
// (the browser now auths against prod.ecobee.com, not api.ecobee.com).
//
// 1. Open ecobee.com in Firefox, sign in.
// 2. DevTools (F12) > Console. Paste this whole file, press Enter.
// 3. Click the SENSORS tile or the temperature dial (anything that fetches).
// 4. Token prints as: TOKEN Bearer eyJ...  -> copy the Bearer eyJ... string.
// 5. Cache it: printf '%s' '<eyJ...>' > ~/.cache/ecobee-skill/token.txt
//
// To POST a change from the browser (when a CLI write returns code 14):
//   edit the body and call: go({selection:{...},thermostat:{...}})

var _origFetch = window.fetch, _tok = null;
window.fetch = function () {
  var o = arguments[1];
  if (o && o.headers) {
    var a = o.headers.Authorization || o.headers.authorization;
    if (a) { _tok = a; console.log('TOKEN', a); }
  }
  return _origFetch.apply(this, arguments);
};

function go(body) {
  if (!_tok) { console.log('click_the_sensors_tile_first'); return; }
  if (!body) { console.log('pass_a_body_object'); return; }
  var x = new XMLHttpRequest();
  x.open('POST', 'https://api.ecobee.com/1/thermostat?format=json');
  x.setRequestHeader('Content-Type', 'application/json');
  x.setRequestHeader('Authorization', _tok);
  x.onload = function () { console.log(JSON.stringify(JSON.parse(x.responseText), null, 2)); };
  x.send(JSON.stringify(body));
}

console.log('ready_click_sensors_tile');
