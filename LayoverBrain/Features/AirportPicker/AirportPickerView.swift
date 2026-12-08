import SwiftUI

struct AirportPickerView: View {
    @Environment(\.dismiss) private var dismiss
    @Binding var selectedAirport: Airport?
    @State private var searchText = ""

    var filtered: [Airport] {
        if searchText.isEmpty { return Airport.all }
        return Airport.all.filter {
            $0.code.localizedCaseInsensitiveContains(searchText) ||
            $0.city.localizedCaseInsensitiveContains(searchText) ||
            $0.name.localizedCaseInsensitiveContains(searchText)
        }
    }

    var body: some View {
        NavigationStack {
            List(filtered) { airport in
                Button(action: {
                    selectedAirport = airport
                    dismiss()
                }) {
                    HStack(spacing: 12) {
                        Text(airport.code)
                            .font(.title3)
                            .fontWeight(.semibold)
                            .foregroundStyle(Color.accentColor)
                            .frame(width: 48, alignment: .leading)
                        VStack(alignment: .leading, spacing: 2) {
                            Text(airport.city)
                                .font(.headline)
                            Text(airport.name)
                                .font(.subheadline)
                                .foregroundStyle(.secondary)
                                .lineLimit(1)
                        }
                        Spacer()
                        if selectedAirport?.code == airport.code {
                            Image(systemName: "checkmark.circle.fill")
                                .foregroundStyle(Color.accentColor)
                        }
                    }
                }
                .buttonStyle(.plain)
            }
            .listStyle(.plain)
            .navigationTitle("choose airport")
            .navigationBarTitleDisplayMode(.inline)
            .searchable(text: $searchText, prompt: "city, airport, or code")
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Cancel") { dismiss() }
                }
            }
        }
    }
}
