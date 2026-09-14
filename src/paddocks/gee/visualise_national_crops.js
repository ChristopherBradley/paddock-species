// National crop-type maps 2017-2025 and the consensus field layer — paddock-species
//
// Nine annual maps (one per season, 944,916 to 1,257,653 polygons each over the same 15,968
// tiles of 9 km) and the consensus field layer (504,122 fields found in at least five of the nine
// seasons). Each annual polygon is classified Canola / Cereal / Legume or carries an abstain
// reason. Each consensus field carries crop_<year> and conf_<year> for every season.
//
// Uploaded by upload_polygons_to_gee.py as 20 table shards per layer, PRIVATE until GRDC has
// reviewed the manuscript, so this script only runs for an account the assets are shared with.
// The annual assets carry no yield columns (upload_polygons_to_gee.py does not extract them), so
// read cereal yield from the GeoPackages on /g/data.
//
// Paste this whole file into code.earthengine.google.com and click Run. Pick a layer and a
// season in the panel, and click a polygon to see its attributes.

// ---------------------------------------------------------------------------------------
// 1. Assets. Field names were shortened to fit the Shapefile DBF 10-character limit that
//    Earth Engine table ingestion enforces:
//      annual:    abstain_reason -> abstain, compactness -> compact, n_feat_present -> n_feat
//      consensus: outline_season -> outline_yr, n_seasons_found -> n_found,
//                 n_seasons_classified -> n_classif, n_crop_groups -> n_groups
// ---------------------------------------------------------------------------------------
var ROOT = 'projects/ee-christopher-bradley/assets/';
var YEARS = ['2017', '2018', '2019', '2020', '2021', '2022', '2023', '2024', '2025'];
var SHARD_IDS = [];
for (var i = 0; i < 20; i++) {
  SHARD_IDS.push('p' + ('00' + i).slice(-3));
}

function loadShards(folder) {
  return ee.FeatureCollection(SHARD_IDS.map(function (id) {
    return ee.FeatureCollection(ROOT + folder + '/' + id);
  })).flatten();
}

function annual(year) {
  return loadShards('paddock_species_national_' + year + '_9km_crops');
}

var consensus = loadShards('paddock_species_national_consensus_2017_2025');

// ---------------------------------------------------------------------------------------
// 2. Classes and colours, the same as the manuscript figures. DBF has no true NULL for text,
//    so an unclassified polygon's class round-trips as an empty string: filter with an
//    allow-list on the three class names, never with notNull.
// ---------------------------------------------------------------------------------------
var CLASSES = ['Canola', 'Cereal', 'Legume'];
var COLOR = {Canola: 'f2c134', Cereal: '8c6d31', Legume: '4472c4', none: 'bbbbbb'};

// .style() rasterises a FeatureCollection into one Image, which tiles in roughly constant time.
// Map.addLayer on the raw million-feature collection is the thing that hangs the map.
function styled(fc, color) {
  return fc.style({color: color, fillColor: color, width: 0});
}

// ---------------------------------------------------------------------------------------
// 3. Drawing. An annual polygon is classified when pred is one of the three classes (this
//    includes polygons flagged abstain = 'no_crop_shape', as in the manuscript totals).
//    A consensus field is coloured by its crop_<year>, and grey when it was found but not
//    classified that season or not matched to that season at all.
// ---------------------------------------------------------------------------------------
var state = {layer: 'Annual map', year: '2024', showNone: false};
var current = null;

function redraw() {
  Map.layers().reset();
  var field = state.layer === 'Annual map' ? 'pred' : 'crop_' + state.year;
  current = state.layer === 'Annual map' ? annual(state.year) : consensus;
  var label = state.layer === 'Annual map' ? state.year : 'consensus, ' + state.year;
  if (state.showNone) {
    var none = current.filter(ee.Filter.inList(field, CLASSES).not());
    Map.addLayer(styled(none, COLOR.none), {}, 'Not classified (' + label + ')');
  }
  CLASSES.forEach(function (cls) {
    Map.addLayer(styled(current.filter(ee.Filter.eq(field, cls)), COLOR[cls]), {}, cls + ' (' + label + ')');
  });
  title.setValue(state.layer === 'Annual map'
    ? 'Annual map, ' + state.year + ' season'
    : 'Consensus fields, class in ' + state.year);
}

// ---------------------------------------------------------------------------------------
// 4. Controls, legend and click-to-inspect.
// ---------------------------------------------------------------------------------------
function legendRow(color, label) {
  var box = ui.Label('', {backgroundColor: color, padding: '8px', margin: '0 8px 4px 0'});
  return ui.Panel([box, ui.Label(label, {margin: '0 0 4px 0'})], ui.Panel.Layout.Flow('horizontal'));
}

var title = ui.Label('', {fontWeight: 'bold', margin: '0 0 6px 0'});
var panel = ui.Panel({style: {position: 'top-left', padding: '8px 12px', width: '260px'}});
panel.add(ui.Label('Crop type 2017-2025', {fontWeight: 'bold', fontSize: '16px'}));
panel.add(ui.Select({
  items: ['Annual map', 'Consensus fields'], value: state.layer,
  onChange: function (v) { state.layer = v; redraw(); }
}));
panel.add(ui.Select({
  items: YEARS, value: state.year,
  onChange: function (v) { state.year = v; redraw(); }
}));
panel.add(ui.Checkbox({
  label: 'Show polygons not classified', value: state.showNone,
  onChange: function (v) { state.showNone = v; redraw(); }
}));
panel.add(title);
CLASSES.forEach(function (cls) { panel.add(legendRow(COLOR[cls], cls)); });
panel.add(legendRow(COLOR.none, 'Not classified'));
var info = ui.Label('Click a polygon to see its attributes.', {whiteSpace: 'pre', fontSize: '11px'});
panel.add(info);
Map.add(panel);

var ANNUAL_KEYS = ['pred', 'confidence', 'p_canola', 'p_cereal', 'p_legume', 'abstain', 'ndvi_amp',
                   'area_ha', 'n_obs', 'stub', 'year'];

Map.onClick(function (coords) {
  info.setValue('Looking up...');
  var hit = current.filterBounds(ee.Geometry.Point([coords.lon, coords.lat])).first();
  hit.evaluate(function (f) {
    if (!f) { info.setValue('No polygon here.'); return; }
    var p = f.properties;
    var keys = state.layer === 'Annual map'
      ? ANNUAL_KEYS
      : ['field_id', 'area_ha', 'n_found', 'n_classif', 'n_groups', 'outline_yr'].concat(
          YEARS.map(function (y) { return 'crop_' + y; }));
    var lines = keys.filter(function (k) { return p[k] !== undefined && p[k] !== ''; })
      .map(function (k) {
        var v = p[k];
        if (k.indexOf('crop_') === 0 && p['conf_' + k.slice(5)] !== undefined && v !== '') {
          v = v + ' (' + Number(p['conf_' + k.slice(5)]).toFixed(2) + ')';
        }
        return k + ': ' + (typeof v === 'number' ? Math.round(v * 1000) / 1000 : v);
      });
    info.setValue(lines.join('\n'));
  });
});

Map.setCenter(135, -30, 5);
Map.style().set('cursor', 'crosshair');
redraw();
