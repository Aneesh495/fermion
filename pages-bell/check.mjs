import assert from "node:assert/strict";
import fs from "node:fs";
import { chromium } from "playwright";
import { summarize } from "./app.mjs";
const [url,file]=process.argv.slice(2),data=JSON.parse(fs.readFileSync(file,"utf8"));
assert.equal(data.cases.length,3);
for(const c of data.cases){assert.equal(summarize(c),c.s);assert.equal(c.counts.length,4);for(const x of c.counts){assert.equal(x.same+x.different,c.shots);assert.equal((x.same-x.different)/c.shots,x.correlation);assert.ok(Math.abs(x.correlation-x.theory)<=c.radius)}}
assert.equal(data.ghzWitness,-.5);
const browser=await chromium.launch({headless:true});try{for(const viewport of [{width:1280,height:800},{width:390,height:844}]){const page=await browser.newPage({viewport});const errors=[],req=[];page.on("pageerror",e=>errors.push(String(e)));page.on("request",r=>req.push(r.url()));await page.goto(url);await page.getByRole("button",{name:"256",exact:true}).waitFor();
for(const c of data.cases){await page.getByRole("button",{name:String(c.shots),exact:true}).click();assert.equal(await page.locator("#s").textContent(),c.s.toFixed(6));assert.deepEqual(JSON.parse(await page.locator("#receipt").textContent()),c);for(let j=0;j<4;j++){await page.locator("#bars button").nth(j).click();const x=c.counts[j];assert.equal(await page.locator("#same").textContent(),String(x.same));assert.equal(await page.locator("#different").textContent(),String(x.different));assert.equal(await page.locator("#corr").textContent(),x.correlation.toFixed(6))}}
assert.equal(await page.locator("#ghz").textContent(),"-0.5");assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),true);assert.deepEqual(errors,[]);assert.ok(req.every(x=>x.startsWith(new URL(url).origin)));await page.close();}}finally{await browser.close()}
console.log("Three original Q# Bell samples, twelve setting controls, actual counts and GHZ fixture verified on both viewports.");
