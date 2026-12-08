import Foundation
import MapKit

/// Finds the top places to go around a hotel, grouped by category.
///
/// Three parallel MapKit searches, one per category. Results keep MapKit's
/// relevance order within each category — that ordering is the "top" in
/// "top places". No ratings or review counts anywhere: MapKit doesn't
/// provide them.
@MainActor
@Observable
final class PlacesService {
    /// Tunable: places must be within this many miles of the hotel.
    static let searchRadiusMiles = 3.0

    /// Cap per category. Fewer, better picks beat a long tail.
    static let maxResultsPerCategory = 5

    enum State: Equatable {
        case idle
        case loading
        case loaded
        case empty
        case failed(String)
    }

    var highlights = NearbyHighlights()
    var state: State = .idle

    func search(around hotel: Hotel) async {
        state = .loading
        highlights = NearbyHighlights()

        async let attractions = searchCategory(.attractions, around: hotel)
        async let foodDrink = searchCategory(.foodDrink, around: hotel)
        async let parks = searchCategory(.parks, around: hotel)

        let (attractionsResult, foodResult, parksResult) = await (attractions, foodDrink, parks)

        highlights = NearbyHighlights(
            attractions: attractionsResult,
            foodDrink: foodResult,
            parks: parksResult
        )
        state = highlights.isEmpty ? .empty : .loaded
    }

    private func searchCategory(_ category: PlaceCategory, around hotel: Hotel) async -> [Place] {
        let meters = Self.searchRadiusMiles * 1609.34
        let region = MKCoordinateRegion(
            center: hotel.coordinate,
            latitudinalMeters: meters * 2,
            longitudinalMeters: meters * 2
        )

        let request = MKLocalSearch.Request()
        request.naturalLanguageQuery = category.searchQuery
        request.region = region
        request.resultTypes = .pointOfInterest

        do {
            let response = try await MKLocalSearch(request: request).start()
            var found: [Place] = []
            var seen = Set<String>()
            for item in response.mapItems {
                let place = Place(mapItem: item, category: category, hotel: hotel)
                guard place.distanceMiles <= Self.searchRadiusMiles else { continue }
                let key = "\(place.name.lowercased())|\(String(format: "%.4f", place.latitude))|\(String(format: "%.4f", place.longitude))"
                guard seen.insert(key).inserted else { continue }
                found.append(place)
                if found.count >= Self.maxResultsPerCategory { break }
            }
            return found
        } catch {
            return []
        }
    }
}
