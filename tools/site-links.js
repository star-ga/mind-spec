/*
 * MIND Specification — link rewrite of the static site build.
 *
 * The build publishes docs/ flattened to the root of dist/: the page docs/rfcs/active.md is rfcs/active.md in the
 * artifact, one level higher than in the repository. A relative link of such a page that leaves docs/ (one `../`
 * more than the depth of the page) and names a file that the build publishes from outside docs/ at the same path
 * (spec/, the listed root files, the syntax rows) loses that one `../`, so the link resolves in the repository and
 * in the artifact.
 *
 * A relative link that leads to no file of the artifact, but to a file or a folder of the repository, becomes a link
 * to that file on GitHub. Every other link, and every line of a fenced code block, is left as it is.
 */

'use strict';

const path = require('path');

const LINK = /\]\(([^()\s]+)\)/g;
const FENCE = /^\s*(```|~~~)/;
const EXTERNAL = /^([a-z][a-z0-9+.-]*:|#|\/)/i;
const GITHUB = 'https://github.com/star-ga/mind-spec';

function makeIsPublished(rootFiles) {
  const listed = new Set(rootFiles);
  return (rel) =>
    listed.has(rel) || rel.startsWith('spec/') || rel.startsWith('tests/conformance/syntax/');
}

function rewriteLinks(body, change) {
  let fenced = false;
  return body
    .split('\n')
    .map((line) => {
      if (FENCE.test(line)) {
        fenced = !fenced;
        return line;
      }
      return fenced ? line : line.replace(LINK, (whole, target) => change(whole, target));
    })
    .join('\n');
}

function rewriteDocsPage(body, pageRel, isPublished) {
  const depth = pageRel.split('/').length - 1;
  const leave = '../'.repeat(depth + 1);
  const stay = '../'.repeat(depth);
  return rewriteLinks(body, (whole, target) => {
    if (!target.startsWith(leave)) return whole;
    const rest = target.slice(leave.length);
    const file = path.posix.normalize(rest.split('#')[0]);
    return isPublished(file) ? `](${stay}${rest})` : whole;
  });
}

// siteRel and repoRel are the places of the page in the artifact and in the repository. inSite(rel) says whether the
// artifact holds rel; kindInRepo(rel) is 'blob' for a file of the repository, 'tree' for a folder, else null.
function rewriteUnpublished(body, siteRel, repoRel, inSite, kindInRepo) {
  const resolve = (page, file) => path.posix.normalize(path.posix.join(path.posix.dirname(page), file));
  return rewriteLinks(body, (whole, target) => {
    if (EXTERNAL.test(target)) return whole;
    const [file, anchor] = target.split('#');
    // A path above the artifact is no file of it, also when the repository has a file there.
    const place = resolve(siteRel, file);
    if (!place.startsWith('..') && inSite(place)) return whole;
    const rel = resolve(repoRel, file).replace(/\/$/, '');
    const kind = rel.startsWith('..') ? null : kindInRepo(rel);
    if (!kind) return whole;
    return `](${GITHUB}/${kind}/main/${rel}${anchor === undefined ? '' : `#${anchor}`})`;
  });
}

module.exports = { makeIsPublished, rewriteDocsPage, rewriteUnpublished };
