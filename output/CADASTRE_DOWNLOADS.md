# State cadastre downloads (14 Dec 2026)

Purpose: compare the national field layer with lot and property lines. Lot lines may be good shelterbelt sites, and they give a partial check on field outlines.

Scripts: `src/cadastre/fetch_cadastre.py` (keyset paging of public ArcGIS REST and GeoServer WFS layers, resumable) and `src/cadastre/fetch_cadastre.pbs` (copyq, 1 CPU, 4 GB, one job per state, one request at a time with a 0.5 s pause).

Data: `/scratch/xe2/cb8590/cadastre/<state>/<source>.parquet`, GeoParquet in EPSG:7844 (GDA2020 lon/lat), all attributes kept. While a job runs, part files sit in `<source>/parts/` and progress is in `<source>/progress.log`. Each `<source>_meta.json` holds the URL, licence, expected row count and rows written. Job ids: `/scratch/xe2/cb8590/cadastre/jobids.txt`. All four jobs started at 18:26 and wrote valid first parts. At the measured 1 to 4 s a request, ACT and TAS should finish within 30 min, QLD in about 1 h, and NSW and VIC in 2 to 3 h. Expected total about 10 GB in about 20 files. A killed job resumes when the same command is resubmitted:

    cd src/cadastre && qsub -N cad_nsw -v SOURCES="nsw_lot nsw_property" fetch_cadastre.pbs

## Status by state

### NSW: downloading (job 186853597)
- Source: NSW Land Parcel and Property Theme, GDA2020 service. Lot layer (3,359,573) and Property layer (4,233,210, Valnet properties as groups of lots).
  `https://portal.spatial.nsw.gov.au/server/rest/services/NSW_Land_Parcel_Property_Theme_multiCRS/FeatureServer/8` and `/12`
- Licence: CC BY 4.0 (Spatial Services). Attribution: © State of New South Wales (Spatial Services, a business unit of the Department of Customer Service NSW).
- No whole-state file is published, so the service is paged at 2,000 features a request.

### VIC: downloading (job 186853600)
- Source: Vicmap Property. Parcel polygons with parcel detail (`v_parcel_mp`, 4,316,659 rows with lot, plan, road flag and crown status) and property polygons (`property_view`, 3,478,666).
  WFS `https://opendata.maps.vic.gov.au/geoserver/wfs`
- Licence: CC BY 4.0.
- Whole-state SHP or GDB files can also be ordered from the Vicmap Data Shop. It asks for an email address and sends a link: https://datashare.maps.vic.gov.au/search?md=2a5f27dd-6a81-5cb0-85ab-db2bdeedef14. The WFS gives the same data without an order.

### QLD: downloading (job 186853602)
- Source: Queensland Spatial Cadastral Fabric (QSCF). Cadastral parcels (layer 115, 3,757,046, every parcel type with lot, plan, tenure and base-parcel flags) and Rural Properties (layer 155, 109,779 named farm properties).
  `https://spatial-gis.information.qld.gov.au/arcgis/rest/services/PlanningCadastre/QSCF_LandParcelPropertyFramework/MapServer`
- Licence: CC BY 4.0. © State of Queensland (Department of Resources).
- The old DCDB stopped updating on 18 April 2026. QSCF is now the official cadastre.
- A whole-state QSCF file (GDB zip, 2.9 GiB) is on QSpatial. It needs an email address, so it is left for you if wanted: search "Queensland Spatial Cadastral Fabric (QSCF) - whole-of-state Queensland - GDA2020" at https://qldspatial.information.qld.gov.au/catalogue/custom/search.page?q=%22Queensland%20Spatial%20Cadastral%20Fabric%22

### TAS: downloading (job 186853605)
- Source: LIST Cadastral Parcels (440,243, with property ID `PID` so lots can be grouped into properties).
  `https://services.thelist.tas.gov.au/arcgis/rest/services/Public/CadastreParcels/MapServer/0`
- Licence: CC BY 3.0 AU, with the Land Tasmania attribution guidelines.
- Municipality zips also exist at https://listdata.thelist.tas.gov.au/opendata/ (`data/LIST_PARCELS_<MUNICIPALITY>.zip`), last rebuilt July 2025. The service is current, so it was used. The service stores Web Mercator, so GDA2020 coordinates carry a datum offset under 1 m.

### ACT: downloading (job 186853605, before TAS)
- Source: ACTGOV BLOCK (152,985 blocks).
  `https://services1.arcgis.com/E5n4f1VY84i0xSjy/arcgis/rest/services/ACTGOV_BLOCKS/FeatureServer/0`
- Licence: CC BY 4.0.

### WA: needs your SLIP account
- Dataset to download: **Cadastre (No Attributes) (LGATE-001)**. It holds every WA parcel boundary (about 2.07 M polygons) with one display-scale field. Lot lines need nothing more.
- Sign up (free): open https://data-downloads.slip.wa.gov.au/Account/Login and click "Register now". Help page: https://toolkit.data.wa.gov.au/hc/en-gb/articles/115009696588
- Then download the GeoPackage: https://data-downloads.slip.wa.gov.au/LGATE-001/Geopackage (catalogue page: https://catalogue.data.wa.gov.au/dataset/cadastre-no-attributes-lgate-001). Copy it to `/scratch/xe2/cb8590/cadastre/wa/` on gadi.
- Licence: the SLIP Personal Use Licence applies unless Landgate authorises other use: https://www.landgate.wa.gov.au/siteassets/documents/location-data-and-services/licensing/slip-transaction-personal-use-licence-300523.pdf. Check that a research paper fits it, or ask Landgate (customerexperience@landgate.wa.gov.au).
- The attributed **Cadastre (Polygon) (LGATE-217)** is marked "Fees Apply" (SLIP subscription). Access is requested by email to customerexperience@landgate.wa.gov.au: https://catalogue.data.wa.gov.au/dataset/cadastre-polygon. It is only needed for lot numbers or tenure.
- The LGATE-001 geometry is also on a public map service with no login (`https://public-services.slip.wa.gov.au/public/rest/services/SLIP_Public_Services/Property_and_Planning/MapServer/2`, 10,000 features a request). It was left alone because of the personal-use licence. If Landgate confirms research use, it can be added to `fetch_cadastre.py` as one more source.

### SA: not open data
- The state parcel cadastre is sold by Land Services SA (minimum fee $250 ex GST, quote by area and purpose): https://www.landservices.com.au/products-and-services/south-australian-cadastral-data/
- The metadata record classes it as restricted: https://location.sa.gov.au/lms/Reports/ReportMetadata.aspx?p_no=832

### NT: not open data
- NT land information is supplied under a data licensing agreement through NTLIS: https://ntlis.nt.gov.au. No cadastre is on the NT open data portal. NT cropping area is small.

## Comparison plan with the field layer

Fields: `/g/data/xe2/cb8590/paddock-species-national-9km/national_paddocks_2017_2025.gpkg` (1,834,808 fields, EPSG:3577). Cropping fields use the definition in `output/BOUNDARY_SHELTER_PADDOCKS.md` (classified in 2 or more seasons, under 20% tree cover inside).

1. Lot lines. Keep base parcels only. In QLD use `is_base` and drop easements, strata, volumetric and secondary interest parcels. In NSW drop stratum lots. Reproject to EPSG:3577, take polygon boundaries per 9 km cell (the `cell` field of the field layer, plus a 50 m margin), and union them so a shared lot line counts once. Property lines come the same way from the NSW, VIC and QLD property layers and from TAS `PID`.
2. Field outline check. Share of field-boundary length within 10 m and within 20 m of a lot line, by state, field size and crop group. The reverse share too: lot-line length inside cropping land that has a field boundary within 10 to 20 m. Shared field boundaries count once, as in the shelter work.
3. Shelterbelt sites. Untreed lot-line length on cropping land: lot lines inside or within 20 m of cropping fields with no tree cover within 10 m (and 20 m as the range), from the 2025 TERN Sentinel-2 layer used in `src/paddocks/boundary_shelter.py`. Split into property boundaries and internal lot lines, and give belt area at 5 to 30 m widths.
4. Figures: share of field boundary near a lot line by state, a 9 km cell map of that share, and untreed lot-line km by state. Report the share of cropping area each state's cadastre covers, since SA, NT and (for now) WA are missing.
5. Compute: one PBS job per state on normalbw, reading fields by bounding box per cell, adapted from `boundary_shelter.py`.
