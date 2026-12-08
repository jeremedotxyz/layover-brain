import Foundation
import MapKit

/// Finds hotels near an airport using MapKit only — no API keys, no backend.
///
/// Search is a straight-line radius from the airport center. MapKit's
/// region is a rough box, so every result is re-checked against the radius
/// and dropped if it's outside it.
@MainActor
@Observable
final class HotelSearchService {
    /// Tunable: hotels must be within this many miles of the airport.
    static let searchRadiusMiles = 5.0

    /// Cap on results kept, nearest first. MapKit returns relevance order;
    /// we re-sort by distance and keep the closest.
    static let maxResults = 20

    enum State: Equatable {
        case idle
        case loading
        case loaded
        case empty
        case failed(String)
    }

    var hotels: [Hotel] = []
    var state: State = .idle

    func search(around airport: Airport) async {
        state = .loading
        hotels = []

        let meters = Self.searchRadiusMiles * 1609.34
        let region = MKCoordinateRegion(
            center: airport.coordinate,
            latitudinalMeters: meters * 2,
            longitudinalMeters: meters * 2
        )

        let request = MKLocalSearch.Request()
        request.naturalLanguageQuery = "hotels"
        request.region = region
        request.resultTypes = .pointOfInterest
        request.pointOfInterestFilter = MKPointOfInterestFilter(including: [.lodging])

        do {
            let response = try await MKLocalSearch(request: request).start()
            var found: [Hotel] = []
            var seen = Set<String>()
            for item in response.mapItems {
                let hotel = Hotel(mapItem: item, airport: airport)
                guard hotel.distanceMiles <= Self.searchRadiusMiles else { continue }
                let key = "\(hotel.name.lowercased())|\(String(format: "%.4f", hotel.latitude))|\(String(format: "%.4f", hotel.longitude))"
                guard seen.insert(key).inserted else { continue }
                found.append(hotel)
            }
            found.sort { $0.distanceMiles < $1.distanceMiles }
            hotels = Array(found.prefix(Self.maxResults))
            state = hotels.isEmpty ? .empty : .loaded
        } catch {
            state = .failed(error.localizedDescription)
        }
    }
}
