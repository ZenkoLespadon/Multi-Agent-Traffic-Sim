from model.traffic_model import TrafficModel

# Active le décorateur @profile dans traffic_model.py avant cette fonction
def run_steps():
    model = TrafficModel("data/craiova_electroputere.osm", num_peds=0, num_cars=100, dt=0.1)
    for _ in range(100):        # suffisamment d’itérations pour que le profiler enregistre
        model.step()

if __name__ == "__main__":
    run_steps()
