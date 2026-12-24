import {build} from '../build.mjs'
import {readFileSync as read,writeFileSync as write,mkdirSync} from 'node:fs'
const {html,monitors}=build(false)
mkdirSync('dist',{recursive:true})
write('dist/cloud.mjs','const html='+JSON.stringify(html.replace('<script>','<script>window.cfDesk=true;</script><script>'))+',monitors='+JSON.stringify(monitors)+';\n'+read('src/api.mjs','utf8')+'\n'+read('cloud/worker.js','utf8'))
