# Attribution and dependency boundaries

Original scheduler, input validation, evidence, reports, tests, synthetic fixtures
and documentation were independently written with AI assistance and use the
[MIT license](LICENSE). DRR is an established algorithm by M. Shreedhar and George
Varghese, credited with other inspiration in [related work](docs/related-work.md).
No comparator implementation, snippets, fixtures or assets were copied/vendored.

Runtime uses only CPython's standard library. It remains under the
[PSF license and incorporated-software notices](https://docs.python.org/3/license.html).
No third-party Python package is installed, downloaded or distributed.

The CI configuration uses separately supplied actions:

- actions/checkout v7.0.1, pinned to 3d3c42e5aac5ba805825da76410c181273ba90b1,
  [MIT license](https://github.com/actions/checkout/blob/3d3c42e5aac5ba805825da76410c181273ba90b1/LICENSE).
- actions/setup-python v6, pinned to ece7cb06caefa5fff74198d8649806c4678c61a1,
  [MIT license](https://github.com/actions/setup-python/blob/ece7cb06caefa5fff74198d8649806c4678c61a1/LICENSE).

The action pins/license references and routine release-inventory conventions
follow a previously verified personal portfolio workflow. CI dependencies are
not bundled, and this project's license does not relicense them. Remote CI has
not been run. No paid services, telemetry or external code-review service are
part of this project.
