# Data availability and redistribution boundaries

## Included

This snapshot includes deterministic synthetic generators, all model source code, frozen synthetic metrics, compact processed experimental summary tables, publication figures, and analysis scripts.

## Not included

The original experimental pickle/IBW files, facility exports, collaborator data, and large per-model reconstruction arrays are not redistributed. Their absence prevents full reruns of the STM, AFM, and paired-pass pipelines from this snapshot alone.

Reasons may include file size, facility policy, collaborator agreements, sample provenance, or pending repository deposition. These restrictions must be confirmed by the authors before publication.

## Reviewer access

Before submission, the authors should select one of the following and state it consistently in the manuscript, Supplementary Material, and repository release:

1. deposit releasable raw and processed data in the archival DOI record;
2. provide controlled reviewer access through the journal submission system; or
3. state a justified request procedure and identify the responsible corresponding author.

## Code repositories

- Original reconstruction framework: `https://github.com/SergeiVKalinin/spm-reconstruction`
- Corresponding-author development repository: `https://github.com/1996suryamandalreddy-maker/spm-reconstruction`
- Reviewer snapshot: the distributed `JAP_supplementary_repository` folder; publication tag, exact commit and archive DOI remain to be assigned.

The snapshot rebuilds synthetic and quantitative panels. Experimental image panels can be reassembled from distributed components, but scientific regeneration requires the non-distributed measurements and reconstruction arrays. Redistribution permission for STM images supplied by Azra must be confirmed before public release.

## Required archival metadata

- archive DOI: **TO BE ASSIGNED**
- GitHub release/tag: **TO BE ASSIGNED**
- exact commit SHA: **TO BE ASSIGNED**
- raw-data access contact: **TO BE CONFIRMED**
- facility and sample metadata permitted for release: **TO BE CONFIRMED**

Processed summary tables do not convert an independently corrupted opposite pass into ground truth. Their permitted interpretation is defined in `MODEL_SCOPE.md`.
