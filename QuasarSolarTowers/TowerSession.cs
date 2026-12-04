using System;
using Sandbox.ModAPI;
using VRage.Game;
using VRage.Game.Components;
using VRage.Game.ModAPI;
using VRage.Utils;

namespace QuasarSolarTowers
{
    // One instance per world, from load to unload. Runs on every client and on the server.
    // Keep only the update methods you use, and the matching MyUpdateOrder flags. See kb/mod-scripting.md.
    [MySessionComponentDescriptor(MyUpdateOrder.AfterSimulation)]
    public class ModSession : MySessionComponentBase
    {
        // The one accepted static: cleared in UnloadData so the world can be garbage collected.
        public static ModSession Instance;

        // Errors in LoadData are swallowed by the game and skip every mod's UnloadData; rethrow them on the first
        // update instead, where ModCrashedException names this mod in the crash window.
        Exception loadError;

        public override void LoadData()
        {
            Instance = this;
            try
            {
                // Register event handlers, network handlers, read config.
            }
            catch(Exception e)
            {
                loadError = e;
                MyLog.Default.WriteLineAndConsole($"{ModContext?.ModName}: LoadData failed: {e}");
            }
        }

        public override void BeforeStart()
        {
            // The world is loaded but not updating yet.
        }

        public override void UpdateAfterSimulation()
        {
            if(loadError != null)
            {
                var e = loadError;
                loadError = null;
                throw new ModCrashedException(e, ModContext);
            }

            // 60 times per second while not paused. Avoid allocations here.
        }

        protected override void UnloadData()
        {
            try
            {
                // Unregister everything registered in LoadData/BeforeStart.
            }
            finally
            {
                Instance = null;
            }
        }
    }
}
