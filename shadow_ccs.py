
# shadow_ccs.py
# Backup Central Core Switch for the Star of Stars Network

from ccs_switch import CCSSwitch
import config


class ShadowCCS(CCSSwitch):

    def __init__(self):

        # Initialize the same functionality as the primary CCS
        super().__init__()

        # Use a different port for the backup switch
        self.port = config.SHADOW_CCS_PORT

    # Start the shadow switch
    def run(self):

        print("[SHADOW CCS] Backup switch initialized")

        print(f"[SHADOW CCS] Listening on port {self.port}")

        print("[SHADOW CCS] Ready for CAS connections")

        # Run the inherited CCS server
        super().run()


# Allow the shadow switch to run independently
if __name__ == "__main__":

    shadow = ShadowCCS()

    try:
        shadow.run()

    except KeyboardInterrupt:
        print("\n[SHADOW CCS] Shutting down")

        shadow.running = False

        if shadow.server_socket is not None:
            shadow.server_socket.close()
