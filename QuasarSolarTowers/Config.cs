using System;
using VRage.Utils;

namespace QuasarSolarTowers
{
    // Every tunable number in one place. The values are phase-2 starting points (MOD.md decisions); phase 5 balances
    // them. Thermal power is in MW of heat, electric power in MW, stored heat in MWh of heat.
    static class Config
    {
        // Entity.Storage key for a tower base's stored heat; claimed in Data/EntityComponents_QST.sbc.
        public static readonly Guid StorageGuid = new Guid("a5348c42-bf77-4424-b0ff-7a8ff4a2e22e");

        // Heliostat
        public const float HeliostatThermalMW = 0.4f;   // heat sent with the sun straight behind the receiver, close by
        public const double FullRange = 150;            // metres: no distance loss up to here
        public const double MaxRange = 400;             // metres: a heliostat does not link to receivers farther away
        public const float FalloffAtMaxRange = 0.7f;    // share of heat left at MaxRange (linear from FullRange)
        public const int RelinkEvaluations = 10;        // look for a nearer receiver every this many evaluations

        // Receiver
        public const float ReceiverIntakeCapMW = 50f;   // heat above this is wasted

        // Tower base
        public const float TurbineMaxMW = 20f;          // electric
        public const float Conversion = 0.40f;          // heat to electricity, in air
        public const float VacuumFactor = 0.5f;         // conversion multiplier in vacuum (no cooling medium)
        public const float BaseStorageMWh = 60f;        // heat one base stores

        // Power distribution group of the turbine: the same as solar panels and wind turbines, so the grid uses it
        // before batteries and reactors (Content/Data/ResourceDistributionGroups.sbc).
        public static readonly MyStringHash SourceGroup = MyStringHash.GetOrCompute("SolarPanels");

        // Timing (game ticks, 60 per second)
        public const int HeliostatPeriod = 100;         // each heliostat is evaluated once per this many ticks, staggered
        public const int PoolPeriod = 10;               // heat pools and turbine limits are updated this often
        public const int DisplayPeriod = 100;           // synced display values are refreshed this often

        // Raycasts
        public const double RayStartOffset = 4.5;       // metres from a heliostat's centre: outside its own 2x2x2 cells
        public const double SunRayLength = 100000;      // metres
    }
}
