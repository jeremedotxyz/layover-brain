import SwiftUI

struct ContentView: View {
    @State private var selectedAirport: Airport? = Airport.find("ATL")
    @State private var showingPicker = false

    var body: some View {
        NavigationStack {
            if let airport = selectedAirport {
                HotelListView(airport: airport)
                    .navigationTitle("layover brain")
                    .navigationBarTitleDisplayMode(.inline)
                    .toolbar {
                        ToolbarItem(placement: .topBarTrailing) {
                            Button {
                                showingPicker = true
                            } label: {
                                Label("Change airport", systemImage: "airplane")
                            }
                        }
                    }
            } else {
                VStack(spacing: 16) {
                    Text("pick an airport")
                        .font(.title2)
                    Button("Choose airport") { showingPicker = true }
                        .buttonStyle(.borderedProminent)
                }
                .navigationTitle("layover brain")
                .navigationBarTitleDisplayMode(.inline)
            }
        }
        .sheet(isPresented: $showingPicker) {
            AirportPickerView(selectedAirport: $selectedAirport)
        }
    }
}
