using System;
using System.Collections.Generic;
using Sandbox.Game;
using Sandbox.ModAPI;
using VRage.Game;
using VRage.Game.Components;
using VRage.Game.ModAPI;
using VRage.Utils;
using VRageMath;

namespace QuasarSolarTowers
{
    // Knows every heliostat, receiver and tower base in the world. On the server it evaluates the heliostats
    // (staggered, each once per Config.HeliostatPeriod ticks) and runs the heat pools: every receiver and base on one
    // grid share one pool. Clients read results from the blocks' synced values; wherever there is a screen (not on a
    // dedicated server) it also moves the mirrors and sets the receivers' glow.
    [MySessionComponentDescriptor(MyUpdateOrder.AfterSimulation)]
    public class TowerSession : MySessionComponentBase
    {
        public static TowerSession Instance;

        public readonly List<HeliostatLogic> Heliostats = new List<HeliostatLogic>();
        public readonly List<ReceiverLogic> Receivers = new List<ReceiverLogic>();
        public readonly List<TowerBaseLogic> Bases = new List<TowerBaseLogic>();

        readonly List<HeliostatLogic>[] buckets = new List<HeliostatLogic>[Config.HeliostatPeriod];
        int nextPhase;
        int tick;
        bool isServer;
        bool hasVisuals; // false on a dedicated server

        readonly Dictionary<long, HeatPool> pools = new Dictionary<long, HeatPool>();
        readonly List<HeatPool> spare = new List<HeatPool>();

        Exception loadError;

        public override void LoadData()
        {
            Instance = this;
            try
            {
                for(int i = 0; i < buckets.Length; i++)
                    buckets[i] = new List<HeliostatLogic>();
                isServer = MyAPIGateway.Session.IsServer;
                hasVisuals = !MyAPIGateway.Utilities.IsDedicated;
            }
            catch(Exception e)
            {
                loadError = e;
                MyLog.Default.WriteLineAndConsole($"{ModContext?.ModName}: LoadData failed: {e}");
            }
        }

        protected override void UnloadData()
        {
            Instance = null;
        }

        public void Register(HeliostatLogic h)
        {
            if(Heliostats.Contains(h))
                return;
            Heliostats.Add(h);
            h.Phase = nextPhase++ % Config.HeliostatPeriod;
            buckets[h.Phase].Add(h);
        }

        public void Unregister(HeliostatLogic h)
        {
            Heliostats.Remove(h);
            buckets[h.Phase].Remove(h);
        }

        public void Register(ReceiverLogic r)
        {
            if(!Receivers.Contains(r))
                Receivers.Add(r);
        }

        public void Unregister(ReceiverLogic r)
        {
            Receivers.Remove(r);
            foreach(var h in Heliostats)
                if(h.Target == r)
                    h.Target = null;
        }

        public void Register(TowerBaseLogic b)
        {
            if(!Bases.Contains(b))
                Bases.Add(b);
        }

        public void Unregister(TowerBaseLogic b)
        {
            Bases.Remove(b);
        }

        public override void UpdateAfterSimulation()
        {
            if(loadError != null)
            {
                var e = loadError;
                loadError = null;
                throw new ModCrashedException(e, ModContext);
            }

            tick++;

            if(hasVisuals)
                UpdateVisuals();

            if(!isServer)
                return;

            var bucket = buckets[tick % Config.HeliostatPeriod];
            if(bucket.Count > 0)
            {
                Vector3D sun = MyVisualScriptLogicProvider.GetSunDirection();
                for(int i = 0; i < bucket.Count; i++)
                    bucket[i].Evaluate(sun, Receivers);
            }

            if(tick % Config.PoolPeriod == 0)
                UpdatePools(tick % Config.DisplayPeriod == 0);
        }

        // Mirror tracking and receiver glow, computed on each client from synced values and the sun direction.
        void UpdateVisuals()
        {
            if(Heliostats.Count > 0)
            {
                int slot = tick % Config.AimPeriod;
                Vector3D sun = Vector3D.Zero;
                Vector3D camera = MyAPIGateway.Session.Camera?.WorldMatrix.Translation ?? Vector3D.Zero;
                bool sunRead = false;
                foreach(var h in Heliostats)
                {
                    if(h.Phase % Config.AimPeriod == slot)
                    {
                        if(!sunRead)
                        {
                            sun = MyVisualScriptLogicProvider.GetSunDirection();
                            sunRead = true;
                        }
                        h.UpdateAim(sun, camera);
                    }
                    h.Animate();
                }
            }

            if(tick % Config.GlowPeriod == 0)
            {
                foreach(var r in Receivers)
                    r.UpdateGlow();
                foreach(var b in Bases)
                    b.UpdateLights();
            }
        }

        void UpdatePools(bool display)
        {
            foreach(var p in pools.Values)
            {
                p.Clear();
                spare.Add(p);
            }
            pools.Clear();

            foreach(var r in Receivers)
            {
                r.IncomingMW = 0;
                r.AimedCount = 0;
            }
            foreach(var h in Heliostats)
            {
                if(h.Target != null)
                {
                    h.Target.AimedCount++;
                    h.Target.IncomingMW += h.ThermalMW;
                }
            }

            foreach(var r in Receivers)
            {
                r.IntakeMW = r.CanReceive ? Math.Min(r.IncomingMW, Config.ReceiverIntakeCapMW) : 0;
                var pool = PoolFor(r.Block.CubeGrid.EntityId);
                pool.Receivers.Add(r);
                pool.IntakeMW += r.IntakeMW;
            }

            foreach(var b in Bases)
            {
                if(b.Block.IsFunctional && b.Block.CubeGrid.Physics != null)
                    PoolFor(b.Block.CubeGrid.EntityId).Bases.Add(b);
                else
                    b.SetMaxOutput(0);
            }

            double dt = Config.PoolPeriod / 60.0;
            foreach(var p in pools.Values)
                p.Update(dt, display);
        }

        HeatPool PoolFor(long gridId)
        {
            HeatPool p;
            if(pools.TryGetValue(gridId, out p))
                return p;
            if(spare.Count > 0)
            {
                p = spare[spare.Count - 1];
                spare.RemoveAt(spare.Count - 1);
            }
            else
                p = new HeatPool();
            pools[gridId] = p;
            return p;
        }
    }

    // The receivers and bases of one grid for one pool update. The heat itself lives in the bases (each holds its
    // share by capacity), so splitting or merging grids keeps it.
    class HeatPool
    {
        public readonly List<ReceiverLogic> Receivers = new List<ReceiverLogic>();
        public readonly List<TowerBaseLogic> Bases = new List<TowerBaseLogic>();
        public double IntakeMW;

        public void Clear()
        {
            Receivers.Clear();
            Bases.Clear();
            IntakeMW = 0;
        }

        public void Update(double dt, bool display)
        {
            double capacity = 0, heat = 0, usedMW = 0;
            int running = 0;
            foreach(var b in Bases)
            {
                capacity += Config.BaseStorageMWh;
                heat += b.HeatMWh;
                if(b.TurbineOn)
                {
                    running++;
                    usedMW += b.OutputMW / b.Efficiency;
                }
            }

            heat = MathHelper.Clamp(heat + (IntakeMW - usedMW) * dt / 3600.0, 0, capacity);

            // What each running turbine may produce until the next update: its share of the stored heat (spent
            // within dt) plus its share of the intake, converted, up to the turbine's rating.
            double heatRateShare = running > 0 ? heat / running * 3600.0 / dt : 0;
            double intakeShare = running > 0 ? IntakeMW / running : 0;
            foreach(var b in Bases)
            {
                b.HeatMWh = capacity > 0 ? heat * Config.BaseStorageMWh / capacity : 0;
                if(b.TurbineOn)
                    b.SetMaxOutput((float)Math.Min(Config.TurbineMaxMW, (heatRateShare + intakeShare) * b.Efficiency));
                else
                    b.SetMaxOutput(0);
            }

            if(!display)
                return;

            foreach(var b in Bases)
                b.UpdateDisplay((float)heat, (float)capacity, (float)IntakeMW);
            foreach(var r in Receivers)
                r.UpdateDisplay(Bases.Count > 0);
        }
    }
}
