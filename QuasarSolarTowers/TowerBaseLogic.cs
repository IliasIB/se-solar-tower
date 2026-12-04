using System;
using System.Text;
using Sandbox.Common.ObjectBuilders;
using Sandbox.Game.Entities;
using Sandbox.Game.EntityComponents;
using Sandbox.ModAPI;
using VRage.Game.Components;
using VRage.Game.ModAPI.Network;
using VRage.ModAPI;
using VRage.ObjectBuilders;
using VRage.Sync;
using VRageMath;

namespace QuasarSolarTowers
{
    // The tower's power block: holds its share of the grid's heat pool and runs a turbine from it. The turbine is a
    // script-made power source (kb/mod-scripting.md, Recipes); the server sets its limit from the heat available
    // (HeatPool), clients copy that limit from a synced field so their power view matches.
    [MyEntityComponentDescriptor(typeof(MyObjectBuilder_UpgradeModule), false, "QST_LG_TowerBase")]
    public class TowerBaseLogic : MyGameLogicComponent
    {
        public IMyUpgradeModule Block;
        MyResourceSourceComponent source;

        // Server state
        public double HeatMWh;
        public float Efficiency = Config.Conversion;

        MySync<float, SyncDirection.FromServer> syncMaxOutput = null; // replaced by the game (SyncHelpers.Compose) when the component is added to the block
        MySync<float, SyncDirection.FromServer> syncPoolHeat = null; // replaced by the game (SyncHelpers.Compose) when the component is added to the block
        MySync<float, SyncDirection.FromServer> syncPoolCapacity = null; // replaced by the game (SyncHelpers.Compose) when the component is added to the block
        MySync<float, SyncDirection.FromServer> syncPoolIntake = null; // replaced by the game (SyncHelpers.Compose) when the component is added to the block
        MySync<float, SyncDirection.FromServer> syncEfficiency = null; // replaced by the game (SyncHelpers.Compose) when the component is added to the block

        public bool TurbineOn { get { return Block.IsWorking && Block.CubeGrid.IsStatic; } }

        public float OutputMW
        {
            get { return source.CurrentOutputByType(MyResourceDistributorComponent.ElectricityId); }
        }

        public override void Init(MyObjectBuilder_EntityBase objectBuilder)
        {
            Block = (IMyUpgradeModule)Entity;

            // Added here, in Init, so the grid registers it with its power system when the block joins it.
            source = new MyResourceSourceComponent();
            source.Init(Config.SourceGroup, new MyResourceSourceInfo
            {
                ResourceTypeId = MyResourceDistributorComponent.ElectricityId,
                DefinedOutput = Config.TurbineMaxMW,
                ProductionToCapacityMultiplier = 1,
                IsInfiniteCapacity = true,
            });
            Entity.Components.Add(source);
            source.SetMaxOutputByType(MyResourceDistributorComponent.ElectricityId, 0);

            LoadHeat();
            NeedsUpdate |= MyEntityUpdateEnum.BEFORE_NEXT_FRAME;
        }

        public override void UpdateOnceBeforeFrame()
        {
            if(Block.CubeGrid?.Physics == null || TowerSession.Instance == null)
                return;

            Efficiency = ComputeEfficiency();
            TowerSession.Instance.Register(this);
            Block.AppendingCustomInfo += AppendInfo;
            if(syncMaxOutput != null)
            {
                syncMaxOutput.ValueChanged += s => ApplyMaxOutput();
                syncPoolHeat.ValueChanged += s => Refresh();
                syncPoolIntake.ValueChanged += s => Refresh();
                syncEfficiency.ValueChanged += s => Refresh();
                if(!MyAPIGateway.Session.IsServer)
                    ApplyMaxOutput();
            }
        }

        public override void Close()
        {
            TowerSession.Instance?.Unregister(this);
            if(Block != null)
                Block.AppendingCustomInfo -= AppendInfo;
        }

        // Server: the turbine's limit until the next pool update.
        public void SetMaxOutput(float mw)
        {
            source.SetMaxOutputByType(MyResourceDistributorComponent.ElectricityId, mw);
            if(syncMaxOutput != null && (Math.Abs(syncMaxOutput.Value - mw) > 0.01f || (mw == 0 && syncMaxOutput.Value != 0)))
                syncMaxOutput.Value = mw;
        }

        void ApplyMaxOutput()
        {
            source.SetMaxOutputByType(MyResourceDistributorComponent.ElectricityId, syncMaxOutput.Value);
        }

        // Server, every Config.DisplayPeriod ticks, with the totals of this base's pool.
        public void UpdateDisplay(float poolHeat, float poolCapacity, float poolIntake)
        {
            Efficiency = ComputeEfficiency();
            if(syncPoolHeat == null)
                return;
            if(Math.Abs(syncPoolHeat.Value - poolHeat) > 0.01f || (poolHeat == 0 && syncPoolHeat.Value != 0))
                syncPoolHeat.Value = poolHeat;
            syncPoolCapacity.Value = poolCapacity;
            if(Math.Abs(syncPoolIntake.Value - poolIntake) > 0.01f)
                syncPoolIntake.Value = poolIntake;
            if(Math.Abs(syncEfficiency.Value - Efficiency) > 0.001f)
                syncEfficiency.Value = Efficiency;
        }

        // Conversion falls to Config.VacuumFactor of itself in vacuum (no cooling medium), linearly with air density.
        float ComputeEfficiency()
        {
            Vector3D p = Block.WorldAABB.Center;
            float air = 0;
            MyPlanet planet = MyGamePruningStructure.GetClosestPlanet(p);
            if(planet != null)
                air = MathHelper.Clamp(planet.GetAirDensity(p), 0f, 1f);
            return Config.Conversion * (Config.VacuumFactor + (1 - Config.VacuumFactor) * air);
        }

        void LoadHeat()
        {
            string s;
            double v;
            if(Entity.Storage != null && Entity.Storage.TryGetValue(Config.StorageGuid, out s)
               && double.TryParse(s, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out v))
                HeatMWh = MathHelper.Clamp(v, 0, Config.BaseStorageMWh);
        }

        public override bool IsSerialized()
        {
            if(MyAPIGateway.Session.IsServer)
            {
                if(Entity.Storage == null)
                    Entity.Storage = new MyModStorageComponent();
                Entity.Storage.SetValue(Config.StorageGuid, HeatMWh.ToString("R", System.Globalization.CultureInfo.InvariantCulture));
            }
            return base.IsSerialized();
        }

        // ---- Lights and screens of the engine room, clients only (TowerSession.UpdateVisuals): Emissive4, white while
        // the turbine can run, amber while the block is on but has no heat, dark when off or damaged (the game does not
        // light Emissive on upgrade modules). Set again every update: a model change (build stage, damage) resets it.
        public void UpdateLights()
        {
            if(!Block.IsWorking)
                Block.SetEmissiveParts("Emissive4", Color.Black, 0);
            else if(syncMaxOutput != null && syncMaxOutput.Value > 0)
                Block.SetEmissiveParts("Emissive4", Config.RoomLight, 1);
            else
                Block.SetEmissiveParts("Emissive4", Config.RoomLightIdle, 0.6f);
        }

        void Refresh()
        {
            Block.RefreshCustomInfo();
            Block.SetDetailedInfoDirty();
        }

        void AppendInfo(Sandbox.ModAPI.IMyTerminalBlock b, StringBuilder sb)
        {
            if(syncPoolHeat == null)
                return;
            float heat = syncPoolHeat.Value, cap = syncPoolCapacity.Value;
            float output = OutputMW;
            sb.Append($"Stored heat: {heat:0.0} / {cap:0} MWh ({(cap > 0 ? heat / cap * 100 : 0):0} %)\n");
            sb.Append($"Heat in: {syncPoolIntake.Value:0.0} MW\n");
            sb.Append($"Turbine output: {output:0.00} MW (what the grid draws)\n");
            sb.Append($"Turbine available: {syncMaxOutput.Value:0.00} / {Config.TurbineMaxMW:0} MW\n");
            sb.Append($"Efficiency: {syncEfficiency.Value * 100:0} %");
            if(syncEfficiency.Value < Config.Conversion - 0.001f)
                sb.Append(" (thin air or vacuum)");
            sb.Append('\n');
            if(!Block.CubeGrid.IsStatic)
                sb.Append("Not on a station: convert the grid to station.\n");
            float drain = syncEfficiency.Value > 0 ? output / syncEfficiency.Value - syncPoolIntake.Value : 0;
            if(drain > 0.01f && heat > 0)
            {
                double hours = heat / drain;
                sb.Append($"Heat lasts: {(int)hours} h {(int)(hours * 60 % 60)} min at this output\n");
            }
        }
    }
}
