const symptoms:Record<string,RegExp>={
  audio:/sound|speaker|headphone|audio|volume/i,python:/pip|module|import|numpy|interpreter/i,
  network:/openrouter/i,adapters:/wi-?fi|ethernet|internet|network adapter|wireless|website/i,storage:/disk|space|storage/i,
  memory:/slow|memory|ram\b/i,battery:/battery|charg/i,display:/gpu|display|graphics|monitor/i,
  printer:/print/i,tools:/gcc|git|java|node|command|compiler/i,
}
export function suggestedCheck(problem:string){
  if (/not a git repository|remote origin already exists/i.test(problem)) return undefined
  return Object.keys(symptoms).find(k=>symptoms[k].test(problem))
}
