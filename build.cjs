const fs=require('fs')
async function build(){
  const css=await require('postcss')([require('tailwindcss')({content:['./web/main.tsx']})])
    .process('@tailwind utilities;', {from:undefined})
  await require('esbuild').build({entryPoints:['web/main.tsx'],bundle:true,minify:true,
    outfile:'dist/app.js'})
  fs.writeFileSync('dist/style.css',fs.readFileSync('web/style.css','utf8')+'\n'+css.css)
  fs.copyFileSync('web/index.html','dist/index.html')
}
build().catch(e=>{console.error(e);process.exitCode=1})
