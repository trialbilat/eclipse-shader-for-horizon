// ============================================================
//  ECLIPSE SHADERS  -  user settings (edited through the in-game menu)
// ============================================================

// ---- Temporal Super Resolution / anti-aliasing
#define TAA
#define RENDER_SCALE 67 //[50 59 67 75 85 100]

// ---- Sun & shadows
const int   shadowMapResolution = 2048; //[1024 1536 2048 3072 4096]
const float shadowDistance      = 112.0; //[64.0 80.0 96.0 112.0 128.0 144.0 160.0 192.0 224.0 256.0]
const float sunPathRotation     = -32.0; //[-50.0 -45.0 -40.0 -35.0 -32.0 -28.0 -20.0 -10.0 0.0 10.0 20.0 30.0 40.0]
#define SHADOW_SAMPLES 4 //[3 4 6 8 12 16]
#define SOFT_SHADOWS
#define CONTACT_SHADOWS
#define SUN_BRIGHTNESS 1.0 //[0.6 0.7 0.8 0.9 1.0 1.1 1.2 1.3 1.4]
#define AMBIENT_BRIGHTNESS 1.0 //[0.6 0.7 0.8 0.9 1.0 1.1 1.2 1.3 1.4]
#define TORCH_BRIGHTNESS 1.0 //[0.5 0.6 0.7 0.8 0.9 1.0 1.1 1.2 1.3 1.4 1.5]
#define CAVE_BRIGHTNESS 1.0 //[0.0 0.25 0.5 0.75 1.0 1.5 2.0 3.0 4.0]

// ---- Global illumination & ambient occlusion
#define GI
#define GI_STEPS 3 //[2 3 4 6 8]
#define GI_STRENGTH 1.0 //[0.0 0.5 0.75 1.0 1.25 1.5 2.0]
#define AO_STRENGTH 1.0 //[0.0 0.25 0.5 0.75 1.0 1.25 1.5]

// ---- Sky
#define CLOUDS
#define CLOUD_STEPS 12 //[8 10 12 16 20 28]
#define CLOUD_COVER 1.0 //[0.5 0.6 0.7 0.8 0.9 1.0 1.1 1.2 1.3 1.4 1.5]
#define CLOUD_SHADOWS
#define NIGHT_SKY 0.50 //[0.20 0.30 0.40 0.50 0.60 0.70 0.80 0.90 1.00]
#define AURORA
#define AURORA_STRENGTH 1.0 //[0.25 0.5 0.75 1.0 1.25 1.5 2.0 3.0]
#define SOLAR_ECLIPSE

// ---- Fog & light shafts
#define VOLUMETRICS
#define VL_STEPS 6 //[4 6 8 12 16 24]
#define FOG_DENSITY 1.0 //[0.0 0.25 0.5 0.75 1.0 1.25 1.5 2.0 3.0]

// ---- Water
#define SSR
#define SSR_STEPS 12 //[8 12 16 24 32]
#define CAUSTICS
#define WAVE_HEIGHT 1.0 //[0.25 0.5 0.75 1.0 1.25 1.5 2.0]
#define WATER_CLARITY 1.0 //[0.5 0.75 1.0 1.25 1.5 2.0]

// ---- Surfaces
#define GENERATED_NORMALS
#define NORMAL_STRENGTH 1.0 //[0.25 0.5 0.75 1.0 1.25 1.5 2.0]
#define RESOURCE_PACK_PBR
//#define PARALLAX
#define WAVING_PLANTS
#define PUDDLES

// ---- Camera & grading
#define BLOOM
#define BLOOM_STRENGTH 1.0 //[0.25 0.5 0.75 1.0 1.25 1.5 2.0]
#define EXPOSURE 1.0 //[0.5 0.6 0.7 0.8 0.9 1.0 1.1 1.2 1.3 1.4 1.5 1.75 2.0]
#define SATURATION 1.0 //[0.5 0.6 0.7 0.8 0.9 1.0 1.1 1.2 1.3 1.4 1.5]
#define CONTRAST 1.0 //[0.8 0.85 0.9 0.95 1.0 1.05 1.1 1.15 1.2]
#define VIGNETTE
#define SHARPENING 0.5 //[0.0 0.25 0.5 0.75 1.0]

// ---- constants
const float shadowIntervalSize = 2.0;
const float shadowDistanceRenderMul = 1.0;
const float entityShadowDistanceMul = 0.35;
const bool  shadowHardwareFiltering1 = true;
const bool  shadowtex0Nearest = true;
const bool  shadowcolor0Nearest = true;
const float ambientOcclusionLevel = 1.0;
const float eyeBrightnessHalflife = 6.0;
const float wetnessHalflife = 200.0;
const float drynessHalflife = 100.0;
