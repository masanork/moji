module.exports = {
  title: '公共情報システム開発のための日本語文字コード入門', // populated into `publication.json`, default to `title` of the first entry or `name` in `package.json`.
  author: '楠 正憲 <MasKusuno@digital.go.jp>', // default to `author` in `package.json` or undefined.
  language: 'ja', // default to undefined.
  size: 'JIS-B5', // paper size.
  theme: ['@vivliostyle/theme-techbook', 'theme/theme.css'], // .css or local dir or npm package. default to undefined.
  // cover: './cover.png',
  entryContext: './manuscripts',

  entry: [
    {
      path: 'cover.md',
      rel: 'contents',
    },
    {
      path: 'toc.md',
      rel: 'contents',
    },
    'intro.md',
    'basic.md',
    'char_origin.md',
    'char_history.md',
    'code_history.md',
    'code_modern.md',
    'unicode_history.md',
    'unicode_tech.md',
    'asia_kanji.md',
    'unicode_impl.md',
    'unicode_practice.md',
    'code_ops.md',
    'unification.md',
    'code_ai.md',
    'code_incident.md',
    'backstage.md',
    'end.md',
    'colophon.md' // `title` is automatically guessed from the file (frontmatter > first heading).
    // {
    //   path: 'epigraph.md',
    //   title: 'Epigraph', // title can be overwritten (entry > file),
    //   theme: '@vivliostyle/theme-whatever', // theme can be set individually. default to the root `theme`.
    // },
    // 'glossary.html', // html can be passed.
  ], // `entry` can be `string` or `object` if there's only single markdown file.
  // entryContext: './manuscripts', // default to '.' (relative to `vivliostyle.config.js`).
  output: [ // path to generate draft file(s). default to '{title}.pdf'
    './moji.pdf', // the output format will be inferred from the name.
     {
       path: './book',
       format: 'webpub',
     },
  ],
  workspaceDir: '.vivliostyle', // directory which is saved intermediate files.
  toc: true, // whether generate and include ToC HTML or not, default to 'false'.
  // cover: './cover.png', // cover image. default to undefined.
  vfm: { // options of VFM processor
     hardLineBreaks: true, // converts line breaks of VFM to <br> tags. default to 'false'.
     disableFormatHtml: true, // disables HTML formatting. default to 'false'.
  },
}
