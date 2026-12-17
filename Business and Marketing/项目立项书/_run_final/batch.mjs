export default async ({ slidep, fs }) => {
  const base = 'D:/course/Business and Marketing/项目立项书/_run_final';
  const deck = await slidep.open(base + '/三带一小组创新项目立项书_图表版.pptx', {
    projectDir: base + '/template',
  });
  const files = [];
  for (let p = 2; p <= 40; p++) files.push(String(p).padStart(2, '0') + '.slide');
  let last = null;
  for (const name of files) {
    const r = await deck.page.append({ dslFile: base + '/slides/' + name });
    last = r;
    fs.appendFileSync(base + '/write-progress.jsonl',
      JSON.stringify({ name, pageIndex: r.pageIndex, slideCount: r.slideCount }) + '\n');
  }
  return { written: files.length, slideCount: last && last.slideCount };
};
