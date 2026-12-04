#!/bin/sh
# 用模擬世界（mc.js / ui.js）跑航海腳本的完整流程測試。需要 Node 18+。
# 用法：sh tools/ship_sailing/test/run.sh
set -e
cd "$(dirname "$0")"
sed -e "s#from '@minecraft/server';#from './mc.js';#" \
    -e "s#from '@minecraft/server-ui';#from './ui.js';#" \
    -e "s#from './ships_data.js';#from '../BP/scripts/ships_data.js';#" \
    ../BP/scripts/main.js > main_t.js
echo '== 流程（旋轉方向照假設）'; node flow.test.mjs | grep -v '^\[bar'
echo '== 流程（遊戲旋轉方向相反，測自動校正）'; node flow.test.mjs swap | grep -v '^\[bar'
echo '== 面向東放船＋擱淺'; node aground.test.mjs | grep -v '^\[bar'
rm -f main_t.js
